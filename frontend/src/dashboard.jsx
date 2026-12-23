import React, { useState } from 'react'
import { FolderOpen, Users, Package, Microscope, Play } from 'lucide-react'
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from 'recharts'
import { useWorkspace, Heading, Range, Empty, Select } from './ui'
import { within } from './records'
import { CaseTable } from './explorer'

const blue = '#376ee6',
  green = '#18a394',
  violet = '#8765d9',
  amber = '#e39a38'
const colors = [blue, green, amber, violet, '#718297']
const labels = ['Total cases', 'Participants', 'Evidence items', 'Forensic exams']
const icons = [FolderOpen, Users, Package, Microscope]
function metrics(cases, all) {
  const people = new Set(cases.flatMap((c) => c.participants.map((n) => n.row.PersonID)))
  const evidence = all?.Evidence || [...new Set(cases.flatMap((c) => c.evidence))]
  const exams =
    all?.ForensicExaminations ||
    evidence.flatMap((e) => e.children.filter((n) => n.table === 'ForensicExaminations'))
  return [cases.length, people.size, evidence.length, exams.length]
}
function periods(rows, group) {
  if (!rows.length) return []
  const start = new Date(rows.at(-1).FilingDate.slice(0, 7) + '-01T00:00:00')
  const last = new Date(rows[0].FilingDate + 'T00:00:00')
  const step = group === 'Monthly' ? 1 : 3
  start.setMonth(Math.floor(start.getMonth() / step) * step)
  const data = []
  while (start <= last) {
    const year = start.getFullYear(),
      m = start.getMonth()
    const name = step === 1 ? start.toLocaleString('en-US', { month: 'short' }) : 'Q' + (m / 3 + 1)
    const month = name + (m === 0 || step === 3 ? ' ’' + String(year).slice(-2) : '')
    const batch = rows.filter(
      (c) =>
        Number(c.FilingDate.slice(0, 4)) === year &&
        Math.floor((Number(c.FilingDate.slice(5, 7)) - 1) / step) === m / step,
    )
    const Criminal = batch.filter((c) => c.CaseType === 'Criminal').length
    data.push({
      month,
      Criminal,
      Civil: batch.filter((c) => c.CaseType === 'Civil').length,
      values: metrics(batch),
    })
    start.setMonth(m + step)
  }
  return data
}

function Series({ index, name, color, spark }) {
  const id = 'fade' + index
  return (
    <>
      <defs>
        <linearGradient id={id} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity={spark ? 0.22 : 0.17} />
          <stop offset="100%" stopColor={color} stopOpacity={0.008} />
        </linearGradient>
      </defs>
      <Area
        type="monotone"
        dataKey={name}
        stroke={color}
        fill={'url(#' + id + ')'}
        strokeWidth={spark ? 2 : 2.6}
        isAnimationActive={false}
        dot={false}
        activeDot={spark ? false : { r: 5 }}
      />
    </>
  )
}
function Inventory({ items }) {
  const [hover, setHover] = useState(null)
  const counts = new Map()
  for (const e of items) counts.set(e.row.EvidenceType, (counts.get(e.row.EvidenceType) || 0) + 1)
  const types = Array.from(counts, ([name, value]) => ({ name, value })).sort(
    (a, b) => b.value - a.value,
  )
  const focus = types.find((t) => t.name === hover)
  return (
    <section className="panel inventory">
      <div className="panelHead">
        <h2>Evidence by type</h2>
      </div>
      {!items.length ? (
        <Empty>No evidence linked to these cases.</Empty>
      ) : (
        <div className="inventoryBody">
          <div className="ring">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={types}
                  dataKey="value"
                  innerRadius="71%"
                  outerRadius="99%"
                  startAngle={90}
                  endAngle={-270}
                  paddingAngle={types.length > 1 ? 2 : 0}
                  stroke="none"
                  isAnimationActive={false}
                  onMouseEnter={(_, i) => setHover(types[i].name)}
                  onMouseLeave={() => setHover(null)}
                >
                  {types.map((t, i) => (
                    <Cell
                      key={t.name}
                      fill={colors[i % colors.length]}
                      opacity={focus && focus !== t ? 0.55 : 1}
                    />
                  ))}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
            <div className="ringLabel">
              <strong>{focus?.value ?? items.length}</strong>
              {focus?.name ?? 'Total items'}
            </div>
          </div>
          <div className="legendList">
            {types.map((t, i) => (
              <div
                key={t.name}
                onMouseEnter={() => setHover(t.name)}
                onMouseLeave={() => setHover(null)}
              >
                <i style={{ background: colors[i % colors.length] }} />
                {t.name}
                <b>{t.value}</b>
                <span>{((100 * t.value) / items.length).toFixed(1)}%</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  )
}
function Breakdown({ cases, inventory }) {
  const [topic, setTopic] = useState('Case status')
  const topics = {
    'Case status': () => cases.map((c) => c.CaseStatus),
    'Case outcomes': () => cases.map((c) => c.FinalDisposition || 'Unrecorded'),
    Jurisdiction: () => cases.map((c) => c.Jurisdiction),
    'Participant roles': () => cases.flatMap((c) => c.participants.map((n) => n.row.ParticipantRole)),
    'Examination types': () =>
      inventory.flatMap((n) =>
        n.children.filter((x) => x.table === 'ForensicExaminations').map((x) => x.row.ExamType),
      ),
    'Homicide weapons': () => {
      const items = new Set(
        cases
          .filter((c) =>
            c.node.children.some(
              (n) => n.table === 'Charges' && /homicide|murder/i.test(n.row.OffenseCategory),
            ),
          )
          .flatMap((c) => c.evidence),
      )
      return [...items].flatMap((e) =>
        e.children.filter((n) => n.table === 'Weapons').map((n) => n.row.WeaponType),
      )
    },
  }
  const values = topics[topic]()
  const counts = new Map()
  for (const value of values) counts.set(value, (counts.get(value) || 0) + 1)
  const groups = [...counts].sort((a, b) => b[1] - a[1])
  return (
    <section className="panel breakdown">
      <div className="panelHead">
        <h2>Record breakdown</h2>
        <Select label="Breakdown" value={topic} set={setTopic} options={Object.keys(topics)} />
      </div>
      {groups.map(([name, count]) => (
        <div className="distribution" key={name}>
          <span>{name}</span>
          <div>
            <div style={{ width: (count / values.length) * 100 + '%' }} />
          </div>
          <b>{count.toLocaleString()}</b>
        </div>
      ))}
      {!values.length && <Empty>No matching records.</Empty>}
      {topic === 'Homicide weapons' && (
        <p>
          Counts distinct weapon exhibits linked to cases with homicide or murder charges. Dealer
          information is unavailable.
        </p>
      )}
    </section>
  )
}
export function Dashboard() {
  const { cases, nodes } = useWorkspace()
  const [range, setRange] = useState({})
  const [group, setGroup] = useState('Monthly')
  const rows = cases.filter((c) => within(c, range))
  const filtered = range.start || range.end
  const values = metrics(rows, !filtered ? nodes : null)
  const months = periods(rows, 'Monthly')
  const inventory = filtered ? [...new Set(rows.flatMap((c) => c.evidence))] : nodes.Evidence
  return (
    <>
      <Heading title="Dashboard" sub="Judicial proceedings and forensic evidence">
        <Range value={range} set={setRange} />
        <a className="button primary" href="#/queries">
          <Play size={16} />
          Run query
        </a>
      </Heading>
      {!rows.length ? (
        <Empty>No filings in this date range. Choose different dates.</Empty>
      ) : (
        <>
          <div className="metrics">
            {labels.map((label, i) => {
              const Icon = icons[i],
                color = [blue, violet, green, amber][i]
              return (
                <div className="panel metric" key={label} style={{ '--accent': color }}>
                  <div className="row">
                    <span className="symbol">
                      <Icon size={18} />
                    </span>
                    {label}
                  </div>
                  <div className="row">
                    <strong>{values[i].toLocaleString()}</strong>
                    <div className="spark" title={label + ' by filing month'}>
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={months} margin={{ top: 4, left: 1, bottom: 0, right: 1 }}>
                          <Series spark index={i} color={color} name={'values[' + i + ']'} />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
          <div className="charts">
            <section className="panel trend">
              <div className="panelHead">
                <h2>Case filings</h2>
                <Select
                  value={group}
                  set={setGroup}
                  label="Time interval"
                  options={['Monthly', 'Quarterly']}
                />
              </div>
              <div className="legend">
                <i style={{ background: blue }} />
                Criminal <i style={{ background: green }} />
                Civil
              </div>
              <div className="graph">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={group === 'Monthly' ? months : periods(rows, group)}
                    margin={{ top: 8, bottom: 0, left: 0, right: 12 }}
                  >
                    <CartesianGrid vertical={false} stroke="#dce3ef" strokeDasharray="4 4" />
                    <XAxis
                      dataKey="month"
                      axisLine={false}
                      tickLine={false}
                      tickMargin={12}
                      minTickGap={8}
                      interval="preserveStartEnd"
                    />
                    <YAxis
                      axisLine={false}
                      tickLine={false}
                      tickMargin={10}
                      width={34}
                      allowDecimals={false}
                    />
                    <Tooltip contentStyle={{ borderRadius: 10 }} />
                    <Series index="criminal" name="Criminal" color={blue} />
                    <Series index="civil" name="Civil" color={green} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </section>
            <Inventory items={inventory} />
          </div>
          <CaseTable compact rows={rows} />
          <Breakdown cases={rows} inventory={inventory} />
        </>
      )}
    </>
  )
}
