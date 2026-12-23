import React, { useState } from 'react'
import { Play, ArrowLeft } from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Tooltip,
  CartesianGrid,
  XAxis,
  YAxis,
  ScatterChart,
  Scatter,
  Legend,
} from 'recharts'
import { Heading, Select, Range, SearchField, Csv, useWorkspace, useRequest, Table, Empty } from './ui'
import { human, distinct, match } from './records'
import catalog from './catalog.json'

const titles = [
  'Homicide cases',
  'Multiple causes of action',
  'Time from offense to disposition',
  'People with multiple roles',
  'Victims with multiple injury findings',
  'Multi-party civil claims',
  'Homicides with multiple scenes',
  'Multiple weapons recovered',
  'Suspected poisoning',
  'Repeated forensic examinations',
  'Chain of custody gaps',
  'Experts across investigations',
  'Conflicting witness accounts',
  'Opposing expert conclusions',
  'Surveillance recordings',
  'Communications as evidence',
  'Digital authenticity challenges',
  'Motions to suppress evidence',
  'Restraining orders and injunctions',
  'Appeals and decisions',
  'Mixed verdicts',
  'Requested vs. awarded damages',
  'Different outcomes for co-defendants',
  'Exclusions by lab and examiner',
  'Ballistics and eyewitness accounts',
  'Evidence shared across cases',
]
const groups = [
  'Criminal',
  'Civil',
  'Criminal',
  'People',
  'People',
  'Civil',
  'Criminal',
  'Evidence',
  'Evidence',
  'Evidence',
  'Evidence',
  'People',
  'People',
  'People',
  'Evidence',
  'Evidence',
  'Evidence',
  'Proceedings',
  'Civil',
  'Proceedings',
  'Criminal',
  'Civil',
  'Criminal',
  'Evidence',
  'Evidence',
  'Evidence',
]
const queries = titles.map((title, i) => ({
  title,
  group: groups[i],
  question: catalog.questions[i],
  id: String(i + 1),
}))
const caveats = {
  3: 'Each case counts once per offense category. Intervals start at the earliest recorded incident, arrest and charge. Final intervals use the case disposition date.',
  5: 'Multiple medical findings may describe the same injury.',
  6: 'The relationship field describes linked cases. Individual party relationships are unavailable.',
  9: 'The examiner conclusion comes from the laboratory examination. Open the case records for medical findings.',
  10: 'Physical exhibits include documents, weapons and biological samples. Digital records and surveillance are excluded.',
  11: 'Gaps must exceed the selected hours. Missing details and inconsistent transfers also qualify.',
  12: 'Results are grouped by examiner across investigations.',
  14: 'Different wording alone cannot establish scientific disagreement.',
  19: 'Hearings are linked at the case level.',
  21: 'Sentences apply to the defendant in the case. An acquittal carries no sentence.',
  22: 'Totals include all damage components in a case. Cases with incomplete amounts are excluded.',
  23: 'Only closed cases with one incident qualify. Charges link to cases, so attribution is ambiguous when a case covers multiple incidents.',
  24: 'The schema supports counts by laboratory, examiner and exclusion reason. Investigative agency links are unavailable.',
  25: 'The records pair eyewitness statements with ballistic findings from the same incident. Court presentation and consistency require separate review.',
  26: 'Appeals refer to the original cases. Evidence use on appeal is unverified.',
}
const ignore = new Set(
  'are how which who what the with cases case find show return all list have were from about tell that where and there for has does any'.split(
    ' ',
  ),
)
function words(text) {
  return text
    .toLowerCase()
    .split(/\W+/)
    .filter((x) => x.length > 1 && !ignore.has(x))
    .map((x) =>
      x
        .replace(/s$/, '')
        .replace(/^murder$/, 'homicide')
        .replace(/^video$/, 'surveillance')
        .replace(/^lab$/, 'laboratory')
        .replace(/^gun$/, 'firearm')
        .replace(/^conflict.*$/, 'conflict')
        .replace(/^exclude.*$/, 'exclusion'),
    )
}
export function suggest(q) {
  if (!q.trim()) return queries
  const number = q.trim().match(/^(?:q(?:uery|uestion)?\s*)?0*(\d+)$/i)
  if (number) return queries.filter((item) => item.id === number[1])
  const terms = words(q)
  return queries
    .map((item) => {
      const name = words(item.title),
        body = words(item.question + ' ' + item.group)
      const score = terms.reduce(
        (s, t) =>
          s + (name.some((w) => w.startsWith(t)) ? 4 : body.some((w) => w.startsWith(t)) ? 1 : 0),
        0,
      )
      return { ...item, score }
    })
    .filter((x) => x.score > 0)
    .sort((a, b) => b.score - a.score)
}
export function Library({ params }) {
  const [q, set] = useState(params.get('q') || ''),
    [category, filter] = useState('')
  const items = suggest(q).filter((item) => !category || category === item.group)
  return (
    <>
      <Heading
        title="Query library"
        sub="Search the 26 project questions in plain English. Select a match to run its SQL."
      />
      <div className="filters">
        <SearchField value={q} onChange={set} placeholder="Which cases had conflicting witnesses?" />
        <Select
          label="Query topic"
          all="All topics"
          value={category}
          set={filter}
          options={distinct(groups)}
        />
      </div>
      <section className="panel">
        {items.map((item) => (
          <a className="queryLink" href={'#/queries/' + item.id} key={item.id}>
            <span className="qid">Q{item.id.padStart(2, '0')}</span>
            <span>
              <b>{item.title}</b>
              <small>{item.question}</small>
            </span>
            <Play size={16} />
          </a>
        ))}
        {!items.length && <Empty>No matching questions. Try a topic such as custody or damages.</Empty>}
      </section>
    </>
  )
}
const charts = {
  A01: [['OffenseCategory', 'Jurisdiction'], 'AvgDays'],
  A02: [['Disposition', 'Jurisdiction'], 'CasePercent'],
  A03: [['LabName', 'ExamType'], 'ExcludedPercent'],
  A04: [['CustodyGroup'], 'ExcludedPercent'],
  A05: [['ClaimType'], 'AvgRequested', 'AvgAwarded'],
  A07: [['Jurisdiction'], 'ConflictCasePercent'],
  A08: [['FirstCaseID', 'SecondCaseID'], 'SharedEvidenceCount'],
  A09: [['Ruling', 'RulingScope'], 'MotionCount'],
  A10: [['OriginalCaseType', 'Decision'], 'AppealCount'],
  A11: [['Jurisdiction'], 'DifferentTextPercent'],
}
function Complexity({ rows }) {
  const [field, set] = useState('EvidenceCount')
  const valid = rows.filter((r) => r.DurationDays != null && r[field] != null)
  const mean = (k) => valid.reduce((s, r) => s + r[k], 0) / valid.length
  const x = mean(field),
    y = mean('DurationDays')
  let xx = 0,
    yy = 0,
    xy = 0
  for (const r of valid) {
    xx += (r[field] - x) ** 2
    yy += (r.DurationDays - y) ** 2
    xy += (r[field] - x) * (r.DurationDays - y)
  }
  return (
    <>
      <Select
        value={field}
        set={set}
        label="Complexity measure"
        options={['EvidenceCount', 'PersonCount', 'MotionCount', 'HearingCount'].map((k) => ({
          value: k,
          label: human(k),
        }))}
      />
      <p>
        {valid.length} complete cases · Pearson r ={' '}
        {valid.length >= 3 && xx * yy > 0 ? (xy / Math.sqrt(xx * yy)).toFixed(3) : 'unavailable'}
      </p>
      <ResponsiveContainer width="100%" height={300}>
        <ScatterChart>
          <CartesianGrid strokeDasharray="4 4" />
          <XAxis
            dataKey={field}
            type="number"
            name={human(field)}
            allowDecimals={false}
            label={{ value: human(field), position: 'insideBottom', offset: -5 }}
          />
          <YAxis
            dataKey="DurationDays"
            type="number"
            name="Days"
            label={{ value: 'Duration (days)', angle: -90 }}
          />
          <Tooltip />
          <Legend verticalAlign="top" />
          {['Criminal', 'Civil'].map((name, i) => (
            <Scatter
              key={name}
              name={name}
              data={valid.filter((r) => r.CaseType === name)}
              fill={i ? '#18a394' : '#376ee6'}
              opacity={0.65}
            />
          ))}
        </ScatterChart>
      </ResponsiveContainer>
    </>
  )
}
function Analysis({ id, rows }) {
  if (id === 'A06') return <Complexity rows={rows} />
  const [keys, ...values] = charts[id]
  const data = rows.map((r) => ({ ...r, label: keys.map((k) => r[k]).join(' · ') }))
  return (
    <ResponsiveContainer width="100%" height={Math.max(180, rows.length * 48 + 70)}>
      <BarChart layout="vertical" data={data} margin={{ left: 10, right: 20 }}>
        <CartesianGrid horizontal={false} stroke="#e4e9f2" />
        <XAxis type="number" tickFormatter={(v) => v.toLocaleString()} />
        <YAxis
          dataKey="label"
          type="category"
          width={Math.min(230, window.innerWidth * 0.33)}
          interval={0}
          fontSize={11}
        />
        <Legend verticalAlign="top" height={42} />
        <Tooltip formatter={(v) => Number(v).toLocaleString()} />
        {values.map((k, i) => (
          <Bar
            key={k}
            dataKey={k}
            name={human(k)}
            fill={i ? '#18a394' : '#376ee6'}
            radius={[0, 4, 4, 0]}
            maxBarSize={28}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  )
}

export function Report({ id, analysis }) {
  const { cases } = useWorkspace()
  const [range, setRange] = useState({}),
    [jurisdiction, setJur] = useState(''),
    [hours, setHours] = useState(24)
  const [search, setSearch] = useState(''),
    [version, reload] = useState(0)
  const item = analysis ? catalog.analyses[id] : queries.find((q) => q.id === id)
  const url =
    '/api/reports/' + id + '?' + new URLSearchParams({ ...range, jurisdiction, hours, version })
  const { data, error } = useRequest(url)
  if (!item) return <Empty>Unknown query.</Empty>
  let rows = data?.rows || []
  if (id === 'A02')
    rows = rows.map((r) => ({
      ...r,
      CasePercent:
        (100 * r.CaseCount) /
        rows.filter((a) => a.Jurisdiction === r.Jurisdiction).reduce((s, a) => s + a.CaseCount, 0),
    }))
  const filtered = rows.filter((row) => match(Object.values(row).join(' '), search))
  return (
    <>
      {!analysis && (
        <a className="back" href="#/queries">
          <ArrowLeft />
          Query library
        </a>
      )}
      <Heading
        title={analysis ? 'Analytics' : 'Q' + id.padStart(2, '0') + ' · ' + item.title}
        sub={analysis ? '11 analyses of synthetic judicial records' : item.question}
      >
        {!analysis && (
          <button className="primary" onClick={() => reload(version + 1)}>
            <Play />
            Run again
          </button>
        )}
      </Heading>
      {analysis && (
        <div className="filters">
          <Select
            label="Analysis"
            value={id}
            set={(v) => (location.hash = '/analytics/' + v)}
            options={Object.entries(catalog.analyses).map(([value, a]) => ({
              value,
              label: value + ' · ' + a.title,
            }))}
          />
          <Select
            label="Jurisdiction"
            value={jurisdiction}
            set={setJur}
            options={distinct(cases.map((c) => c.Jurisdiction))}
            all="All jurisdictions"
          />
          <Range value={range} set={setRange} />
        </div>
      )}
      {id === '11' && (
        <form
          className="actions"
          onSubmit={(e) => {
            e.preventDefault()
            setHours(e.currentTarget.hours.value)
          }}
        >
          <label>
            Gap over <input type="number" min="0" name="hours" defaultValue={hours} required /> hours
          </label>
          <button>Apply</button>
        </form>
      )}
      {caveats[id] && <p className="note">{caveats[id]}</p>}
      {error ? (
        <Empty>
          {error} <button onClick={() => reload(version + 1)}>Retry</button>
        </Empty>
      ) : !data ? (
        <Empty>Running query…</Empty>
      ) : (
        <>
          {analysis && (
            <section className="panel block">
              <h2>{item.title}</h2>
              <p>{item.note}</p>
              {rows.length > 0 && <Analysis id={id} rows={rows} />}
            </section>
          )}
          <section className="panel">
            <div className="panelHead">
              <h2>Results ({filtered.length})</h2>
              <div className="actions">
                <SearchField value={search} onChange={setSearch} placeholder="Filter results" />
                <Csv
                  name={'report-' + id}
                  rows={filtered}
                  columns={id === 'A02' ? undefined : data.columns}
                />
              </div>
            </div>
            <Table key={url + search} rows={filtered} />
          </section>
          <details className="panel block">
            <summary>View MySQL statement</summary>
            <pre>{data.sql}</pre>
            {data.params.length > 0 && <p>Bound parameters · {JSON.stringify(data.params)}</p>}
          </details>
        </>
      )}
    </>
  )
}
