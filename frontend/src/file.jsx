import React, { useState, useEffect, useMemo, useRef } from 'react'
import { Network } from 'vis-network'
import { ArrowLeft, Landmark, ChevronRight, FileText, User, Package } from 'lucide-react'
import { useWorkspace, Modal, Save, Heading, Empty, SearchField, Table, Select, Csv } from './ui'
import { caseFile, human, date, match, distinct } from './records'

function details(n) {
  return (
    <dl>
      {Object.entries(n.row).map(([k, v]) => (
        <React.Fragment key={k}>
          <dt>{human(k)}</dt>
          <dd>{v ?? '—'}</dd>
        </React.Fragment>
      ))}
    </dl>
  )
}
const neighbors = (n) => [...new Set([...n.parents, ...n.children])]
function RecordButton({ node, select }) {
  const Icon =
    node.table === 'CaseParticipants' || node.table === 'People'
      ? User
      : node.table === 'Evidence'
        ? Package
        : FileText
  return (
    <button className="record" onClick={() => select(node)}>
      <Icon />
      <span>
        <small>{human(node.table)}</small>
        {node.label}
      </span>
      <ChevronRight />
    </button>
  )
}
export function Inspector({ node, close, records }) {
  const { usage } = useWorkspace()
  const [stack, setStack] = useState([node])
  const active = stack.at(-1)
  const links = neighbors(active).filter((n) => !records || records.includes(n) || n.table === 'Cases')
  return (
    <Modal close={close}>
      {stack.length > 1 && (
        <button className="plain link" onClick={() => setStack(stack.slice(0, -1))}>
          <ArrowLeft />
          Back
        </button>
      )}
      <p>{human(active.table)}</p>
      <h2>{active.label}</h2>
      {details(active)}
      {active.table === 'Cases' && (
        <a href={'#/cases/' + active.row.CaseID} onClick={close}>
          Open case <ChevronRight />
        </a>
      )}
      {usage.get(active)?.map((c) => (
        <a key={c.CaseID} href={'#/cases/' + c.CaseID} onClick={close}>
          {c.CaseNumber} <ChevronRight />
        </a>
      ))}
      <h3>Linked records ({links.length})</h3>
      <div className="stack">
        {links.map((n) => (
          <RecordButton
            key={n.id}
            node={n}
            select={(n) => {
              setStack([...stack, n])
              document.querySelector('dialog').scrollTop = 0
            }}
          />
        ))}
      </div>
    </Modal>
  )
}
function Posture({ c, records, select }) {
  const filed = { label: 'Filed', value: date(c.FilingDate) }
  const stages = [
    filed,
    { label: 'Hearings', value: records.filter((n) => n.table === 'Hearings').length + ' recorded' },
    { label: c.CaseStatus, value: c.FinalDisposition || 'Awaiting disposition' },
  ]
  for (const a of records.filter((n) => n.table === 'Appeals'))
    stages.push({ label: 'Appeal', value: a.row.Decision || 'Pending' })
  const groups = [
    ['Bench', ['Judge']],
    ['Plaintiff & prosecution', ['Plaintiff', 'Plaintiff counsel', 'Prosecutor']],
    ['Defense', ['Defendant', 'Defense counsel']],
    ['Other participants', []],
  ]
  const asButtons = (rows) => rows.map((n) => <RecordButton key={n.id} node={n} select={select} />)
  const recordsFor = (...tables) => records.filter((n) => tables.includes(n.table))
  const otherEvidence = recordsFor('Evidence').filter((n) => !c.evidence.includes(n))
  return (
    <>
      <section className="panel posture">
        <div className="row">
          <Landmark />
          <h2>{c.CourtName}</h2>
        </div>
        <div className="stages">
          {stages.map((s, i) => (
            <div key={i}>
              <small>{s.label}</small>
              {s.value}
            </div>
          ))}
        </div>
        <div className="parties">
          {groups.map(([name, roles], i) => {
            const members = c.participants.filter((n) =>
              i === 3
                ? !groups.some((g) => g[1].includes(n.row.ParticipantRole))
                : roles.includes(n.row.ParticipantRole),
            )
            return members.length ? (
              <div key={name}>
                <h3>{i === 1 ? (c.CaseType === 'Civil' ? 'Plaintiff' : 'Prosecution') : name}</h3>
                {asButtons(members)}
              </div>
            ) : null
          })}
        </div>
      </section>
      {[
        ['Charges & claims', recordsFor('Charges', 'CivilClaims', 'Damages')],
        ['Case evidence', c.evidence],
        ['Other evidence from the investigation', otherEvidence],
        [
          'Proceedings & decisions',
          recordsFor('Motions', 'Hearings', 'Verdicts', 'Sentences', 'Appeals', 'EvidenceAdmissibility'),
        ],
        ['Related cases', recordsFor('RelatedCases')],
      ].map(([name, rows]) => {
        return rows.length ? (
          <section key={name} className="panel block">
            <h2>{name}</h2>
            <div className="tiles">{asButtons(rows)}</div>
          </section>
        ) : null
      })}
    </>
  )
}

function Board({ records, c, select }) {
  const canvas = useRef()
  const [focus, setFocus] = useState(c.evidence[0] || c.node)
  const [depth, setDepth] = useState('1')
  const [picked, pick] = useState(focus)
  const visible = useMemo(() => {
    let shown = new Set([focus])
    for (let i = 0; i < Number(depth); i++) {
      for (const node of [...shown])
        for (const n of neighbors(node)) if (records.includes(n)) shown.add(n)
    }
    return [...shown]
  }, [focus, depth, records])
  useEffect(() => {
    const colors = {
      People: '#dcd7fc',
      CaseParticipants: '#dcd7fc',
      Evidence: '#acede1',
      CrimeScenes: '#ffdeb1',
      IncidentEvents: '#ffdeb1',
      Cases: '#b5cffc',
    }
    const nodes = visible.map((n) => ({
      id: n.id,
      label: human(n.table) + '\n' + n.label.slice(0, 30),
      color: colors[n.table] || '#e2e9f4',
      borderWidth: n === focus ? 3 : 1,
    }))
    const edges = visible.flatMap((n) =>
      n.parents.filter((p) => visible.includes(p)).map((p) => ({ from: n.id, to: p.id })),
    )
    const graph = new Network(
      canvas.current,
      { nodes, edges },
      {
        nodes: { shape: 'box', margin: 10, font: { face: 'Arial', size: 15 }, borderWidthSelected: 4 },
        edges: { color: { color: '#91a5c1', highlight: '#215fce' }, smooth: false, width: 1.6 },
        physics: {
          solver: 'repulsion',
          repulsion: { nodeDistance: 220, springLength: 210 },
          stabilization: { iterations: 150 },
        },
        layout: { randomSeed: 12 },
        interaction: { hover: true },
      },
    )
    graph.once('stabilizationIterationsDone', () => {
      graph.setOptions({ physics: false })
      graph.fit()
    })
    graph.on('selectNode', ({ nodes }) => pick(visible.find((n) => n.id === nodes[0])))
    graph.selectNodes([focus.id])
    pick(focus)
    return () => graph.destroy()
  }, [visible, focus])
  return (
    <section className="panel block">
      <div className="actions">
        <Select
          value={focus.id}
          label="Focus record"
          set={(id) => setFocus(records.find((n) => n.id === id))}
          options={records.map((n) => ({ value: n.id, label: human(n.table) + ' · ' + n.label }))}
        />
        <Select
          value={depth}
          set={setDepth}
          label="Relationship depth"
          options={[1, 2, 3, 4].map((d) => ({
            value: String(d),
            label: d + ' link' + (d === 1 ? '' : 's'),
          }))}
        />
      </div>
      <p>Drag to rearrange, scroll to zoom, or select a record to highlight its links.</p>
      <div className="board">
        <div className="network" ref={canvas} />
        <div>
          <h3>{picked.label}</h3>
          <div className="actions">
            <button onClick={() => select(picked)}>Inspect</button>
            <button onClick={() => setFocus(picked)} disabled={picked === focus}>
              Focus here
            </button>
          </div>
          {details(picked)}
        </div>
      </div>
    </section>
  )
}
function Timeline({ records, select }) {
  const events = records
    .flatMap((n) =>
      Object.entries(n.row)
        .filter(
          ([k, v]) =>
            v &&
            /Date$|Time$|Timestamp$|^Recording(Start|End)$|^Estimated(Arrival|Departure)$/.test(k) &&
            /^\d{4}-/.test(v),
        )
        .map(([key, value]) => ({ n, key, value })),
    )
    .sort((a, b) => a.value.localeCompare(b.value))
  return (
    <section className="panel block">
      {events.map(({ n, key, value }) => (
        <button className="event" key={n.id + key} onClick={() => select(n)}>
          <span>
            {date(value)}
            <small>{value.slice(11)}</small>
          </span>
          <i />
          <span>
            <small>{human(key)}</small>
            {n.label}
          </span>
          <ChevronRight />
        </button>
      ))}
    </section>
  )
}
function Records({ records, select, c }) {
  const [q, set] = useState(''),
    [table, filter] = useState('')
  const tables = distinct(records.map((n) => n.table))
  return (
    <>
      <div className="filters">
        <SearchField value={q} onChange={set} placeholder="Search all case records" />
        <Select
          label="Record type"
          options={tables.map((t) => ({ label: human(t), value: t }))}
          all="All tables"
          set={filter}
          value={table}
        />
      </div>
      {tables
        .filter((t) => !table || t === table)
        .map((t) => {
          const entries = records.filter(
            (n) => n.table === t && match([human(t), n.label, ...Object.values(n.row)].join(' '), q),
          )
          const rows = entries.map((n) => n.row)
          return rows.length ? (
            <section key={t} className="panel space">
              <div className="panelHead">
                <h2>
                  {human(t)} ({rows.length})
                </h2>
                <Csv rows={rows} name={c.CaseNumber + '-' + t} />
              </div>
              <Table rows={rows} onSelect={(row) => select(entries.find((n) => n.row === row))} />
            </section>
          ) : null
        })}
      {!records.some(
        (n) =>
          (!table || n.table === table) &&
          match([human(n.table), n.label, ...Object.values(n.row)].join(' '), q),
      ) && <Empty>No matching records.</Empty>}
    </>
  )
}
export function CaseFile({ id, tab = 'posture' }) {
  const { caseMap } = useWorkspace()
  const c = caseMap.get(Number(id))
  const [node, select] = useState(null)
  const records = useMemo(() => (c ? caseFile(c) : []), [c])
  if (!c)
    return (
      <Empty>
        Case unavailable. <a href="#/cases">Browse cases</a>
      </Empty>
    )
  const props = { c, records, select }
  const views = { posture: Posture, board: Board, timeline: Timeline, records: Records }
  const View = views[tab] || Posture
  return (
    <>
      <Heading title={c.CaseNumber} sub={[c.CaseType, c.matter, c.Jurisdiction].join(' · ')}>
        <Save id={c.CaseID} />
        <a href="#/cases" className="button">
          All cases
        </a>
      </Heading>
      <nav className="tabs">
        {Object.keys(views).map((k, i) => (
          <a key={k} href={'#/cases/' + id + '/' + k} className={tab === k ? 'current' : ''}>
            {['Trial posture', 'Evidence board', 'Timeline', 'Case records'][i]}
          </a>
        ))}
      </nav>
      <View {...props} />
      {node && <Inspector node={node} records={records} close={() => select(null)} />}
    </>
  )
}
