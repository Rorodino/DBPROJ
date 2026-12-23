import { readFileSync, existsSync } from 'node:fs'
import { DatabaseSync } from 'node:sqlite'
import mysql from 'mysql2/promise'

for (const path of ['./.env', '../.env']) {
  const env = new URL(path, import.meta.url)
  if (existsSync(env)) process.loadEnvFile(env)
}
const { DB_NAME, DB_USER, DB_PASSWORD, DB_PORT, DB_HOST } = process.env
export const source = DB_NAME || DB_USER ? 'MySQL' : 'SQL snapshot'
const read = (name) =>
  readFileSync(new URL(`../sql/Judicial_Proceedings_${name}.sql`, import.meta.url), 'utf8')

// Keep the UI's relationship graph in sync with the supplied composite keys.
const ddl = read('DDL').split('DELIMITER')[0]
export const schema = {}
const fields = (text) => text.split(',').map((field) => field.trim())
for (const [, table, body] of ddl.matchAll(/CREATE TABLE (\w+) \(([\s\S]+?)\n\);/g)) {
  const primary = fields(body.match(/PRIMARY KEY \((.+)\)/)[1])
  const links = Array.from(
    body.matchAll(/FOREIGN KEY \((.+?)\) REFERENCES (\w+)\((.+?)\)/g),
    ([, local, parent, remote]) => ({ local: fields(local), parent, remote: fields(remote) }),
  )
  schema[table] = { primary, links }
}

const statements = new Map()
function register(file, marker) {
  const blocks = read(file).split(marker)
  for (let i = 1; i < blocks.length; i += 2) {
    const sql = blocks[i + 1].trim().replace(/;$/, '')
    if (!/^SELECT\b/i.test(sql)) throw Error('Expected a SELECT statement')
    statements.set(blocks[i], sql)
  }
}
register('All_26_Queries', /^-- Question (\d+)\s*$/gm)
register('Analytics', /^-- (A\d+) \|[^\n]+/gm)

export function report(id, filters) {
  let sql = statements.get(id)
  if (!sql) throw new RangeError('Unknown query')
  const params = []
  if (id === '11') {
    const hours = Number(filters.hours ?? 24)
    if (
      filters.hours === '' ||
      !Number.isSafeInteger(hours * 3600) ||
      !Number.isInteger(hours) ||
      hours < 0
    )
      throw new RangeError('Enter whole, nonnegative hours.')
    sql = sql.replace('> 24 * 3600', '> ? * 3600')
    params.push(hours)
  }
  if (id.startsWith('A')) {
    const { start, end, jurisdiction } = filters
    for (const date of [start, end]) {
      if (!date) continue
      const parsed = new Date(date)
      if (
        !/^\d{4}-\d{2}-\d{2}$/.test(date) ||
        !Number.isFinite(parsed.getTime()) ||
        parsed.toISOString().slice(0, 10) !== date
      )
        throw new RangeError('Invalid filing date.')
    }
    if (start && end && start > end) throw new RangeError('The end date must follow the start date.')
    for (const [marker, alias] of [
      ['/* CASE_FILTER */ 1=1', 'c'],
      ['/* SECOND_CASE_FILTER */ 1=1', 'c2'],
    ]) {
      if (!sql.includes(marker)) continue
      const clauses = []
      if (jurisdiction) {
        clauses.push(`${alias}.CourtID IN (SELECT CourtID FROM Courts WHERE Jurisdiction=?)`)
        params.push(jurisdiction)
      }
      if (start) {
        clauses.push(`${alias}.FilingDate >= ?`)
        params.push(start)
      }
      if (end) {
        clauses.push(`${alias}.FilingDate <= ?`)
        params.push(end)
      }
      sql = sql.replace(marker, clauses.join(' AND ') || '1=1')
    }
  }
  return { sql, params }
}

function snapshot() {
  const db = new DatabaseSync(':memory:')
  db.exec(ddl)
  const data = read('Data')
  db.exec(data.slice(data.indexOf('INSERT INTO'), data.lastIndexOf('COMMIT;')))
  db.exec('PRAGMA query_only=ON')
  db.function('DATEDIFF', (later, earlier) =>
    later && earlier
      ? (Date.parse(later.slice(0, 10)) - Date.parse(earlier.slice(0, 10))) / 86400000
      : null,
  )
  db.function('seconds_between', (start, end) =>
    start && end
      ? (Date.parse(end.replace(' ', 'T') + 'Z') - Date.parse(start.replace(' ', 'T') + 'Z')) / 1000
      : null,
  )
  db.function('LOCATE', (needle, value) => (value == null ? null : value.indexOf(needle) + 1))
  db.aggregate('STDDEV_SAMP', {
    start: () => ({ n: 0, mean: 0, sum: 0 }),
    step(state, x) {
      if (x != null) {
        const delta = x - state.mean
        state.mean += delta / ++state.n
        state.sum += delta * (x - state.mean)
      }
      return state
    },
    result: ({ n, sum }) => (n > 1 ? Math.sqrt(sum / (n - 1)) : null),
  })
  db.aggregate('sorted_list', {
    start: () => new Set(),
    step: (set, value) => (value == null ? set : set.add(value)),
    result: (set) => (set.size ? [...set].sort().join(', ') : null),
  })
  return (sql, params = []) => {
    const local = sql
      .replaceAll('TIMESTAMPDIFF(SECOND,', 'seconds_between(')
      .replaceAll('BINARY TRIM', 'TRIM')
      .replaceAll('LEAST(', 'MIN(')
      .replaceAll('GREATEST(', 'MAX(')
      .replace(/GROUP_CONCAT\(DISTINCT (\w+\.\w+) ORDER BY .*? SEPARATOR ', '\)/g, 'sorted_list($1)')
    const stmt = db.prepare(local)
    return { rows: stmt.all(...params), columns: stmt.columns().map((col) => col.name) }
  }
}

function live() {
  if (!DB_USER || !DB_NAME) throw Error('Set both DB_USER and DB_NAME for MySQL.')
  const pool = mysql.createPool({
    host: DB_HOST || 'localhost',
    port: Number(DB_PORT || 3306),
    socketPath: process.env.DB_SOCKET,
    database: DB_NAME,
    user: DB_USER,
    password: DB_PASSWORD,
    dateStrings: true,
    decimalNumbers: true,
    connectionLimit: 4,
    connectTimeout: 5000,
  })
  return async (run) => {
    const connection = await pool.getConnection()
    try {
      // The data import writes TIMESTAMP values in UTC.
      await connection.query("SET SESSION time_zone = '+00:00'")
      await connection.query('START TRANSACTION READ ONLY')
      const result = await run(async (sql, params = []) => {
        const [rows, fields] = await connection.execute(sql, params)
        return { rows, columns: fields.map((field) => field.name) }
      })
      await connection.commit()
      return result
    } catch (error) {
      await connection.rollback()
      throw error
    } finally {
      connection.release()
    }
  }
}

const local = source === 'SQL snapshot' ? snapshot() : null
export const readDatabase = local ? (run) => run(local) : live()
