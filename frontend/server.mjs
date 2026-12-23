import express from 'express'
import { fileURLToPath } from 'node:url'
import { schema, source, readDatabase, report } from './database.mjs'

const app = express()
app.disable('x-powered-by')
app.use('/api', (req, res, next) => {
  res.set('Cache-Control', 'no-store')
  if (!['127.0.0.1', 'localhost'].includes(req.hostname)) return res.sendStatus(403)
  next()
})
app.get('/api/records', async (req, res) => {
  const tables = await readDatabase(async (query) => {
    const records = {}
    for (const name of Object.keys(schema)) {
      records[name] = (await query(`SELECT * FROM ${name}`)).rows
    }
    return records
  })
  res.json({ schema, source, tables })
})
app.get('/api/reports/:id', async (req, res) => {
  const { sql, params } = report(req.params.id, req.query)
  const result = await readDatabase((query) => query(sql, params))
  res.json({ ...result, sql, params })
})
app.use((error, req, res, next) => {
  if (error instanceof RangeError) return res.status(400).json({ error: error.message })
  console.error('Database request failed', error.code)
  res
    .status(500)
    .json({
      error: `Unable to load ${source} records. Check connection settings and schema, then retry.`,
    })
})
app.use(express.static(fileURLToPath(new URL('dist/', import.meta.url))))
app.get('/', (req, res) => res.sendFile(fileURLToPath(new URL('index.html', import.meta.url))))
const port = Number(process.env.PORT || 4173)
app.listen(port, '127.0.0.1', (error) => {
  if (error) {
    const message =
      error.code === 'EADDRINUSE' ? `Port ${port} is already in use.` : error.message
    console.error(`Docket could not start. ${message}`)
    process.exitCode = 1
    return
  }
  console.log(`Docket · ${source} · http://127.0.0.1:${port}`)
})
