import React, { useState } from 'react'
import { ChevronRight, ArrowRight, FolderOpen } from 'lucide-react'
import {
  useWorkspace,
  Heading,
  SearchField,
  Select,
  Range,
  Save,
  Pager,
  Empty,
  Csv,
  SortHeader,
  sorted,
  Table,
} from './ui'
import { distinct, date, within, match } from './records'
import { Inspector } from './file'

const fields = {
  CaseNumber: 'Case number',
  matter: 'Matter',
  CaseType: 'Type',
  Jurisdiction: 'Jurisdiction',
  FilingDate: 'Filed',
  CaseStatus: 'Status',
}
export function CaseTable({ rows, compact = false }) {
  const [page, setPage] = useState(0)
  const [order, setOrder] = useState({})
  if (!rows.length) return <Empty>No cases match this selection.</Empty>
  const current = Math.min(page, Math.ceil(rows.length / 12) - 1)
  return (
    <section className="panel caseTable">
      {compact && (
        <div className="panelHead">
          <h2>Recent filings</h2>
          <a href="#/cases">
            View all cases <ArrowRight size={16} />
          </a>
        </div>
      )}
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {Object.entries(fields).map(([col, label]) =>
                compact ? (
                  <th key={col}>{label}</th>
                ) : (
                  <SortHeader key={col} col={col} order={order} set={setOrder}>
                    {label}
                  </SortHeader>
                ),
              )}
              <th />
              <th />
            </tr>
          </thead>
          <tbody>
            {sorted(rows, order)
              .slice(current * 12, current * 12 + (compact ? 5 : 12))
              .map((c) => (
                <tr
                  className="clickable"
                  key={c.CaseID}
                  onClick={() => (location.hash = '/cases/' + c.CaseID)}
                >
                  <td>
                    <a href={'#/cases/' + c.CaseID}>{c.CaseNumber}</a>
                  </td>
                  <td className="matter" title={c.matter}>
                    {c.matter}
                  </td>
                  <td>
                    <span className={'tag ' + c.CaseType}>{c.CaseType}</span>
                  </td>
                  <td>{c.Jurisdiction}</td>
                  <td>{date(c.FilingDate)}</td>
                  <td>
                    <span className={'status ' + c.CaseStatus}>{c.CaseStatus}</span>
                  </td>
                  <td>
                    <Save id={c.CaseID} />
                  </td>
                  <td>
                    <ChevronRight size={16} />
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
      {!compact && <Pager page={current} set={setPage} total={rows.length} />}
    </section>
  )
}
export function Explorer({ bookmarks, params }) {
  const { cases, saved } = useWorkspace()
  const collection = bookmarks ? cases.filter((c) => saved.includes(c.CaseID)) : cases
  const filter = Object.fromEntries(params)
  function change(patch) {
    const next = new URLSearchParams({ ...filter, ...patch })
    for (const key of [...next.keys()]) if (!next.get(key)) next.delete(key)
    history.replaceState(null, '', location.hash.split('?')[0] + '?' + next)
    dispatchEvent(new Event('hashchange'))
  }
  const keys = ['CaseType', 'CaseStatus', 'Jurisdiction', 'CourtLevel']
  const rows = collection.filter(
    (c) =>
      within(c, filter) &&
      match(c.search, filter.q || '') &&
      keys.every((k) => !filter[k] || c[k] === filter[k]),
  )
  return (
    <>
      <Heading
        title={bookmarks ? 'Saved cases' : 'Case explorer'}
        sub={rows.length + ' of ' + collection.length + ' cases'}
      >
        <Csv
          name="cases"
          rows={rows}
          columns={[...Object.keys(fields), 'CourtName', 'FinalDisposition', 'DispositionDate']}
        />
      </Heading>
      {bookmarks && !collection.length ? (
        <div className="panel empty">
          <FolderOpen />
          <p>Bookmark a case to save it in this browser.</p>
          <a href="#/cases">
            Browse cases <ArrowRight />
          </a>
        </div>
      ) : (
        <>
          <div className="filters">
            <SearchField
              placeholder="Case number, participant or matter"
              value={filter.q || ''}
              onChange={(q) => change({ q })}
            />
            {keys.map((k, i) => (
              <Select
                key={k}
                label={k}
                value={filter[k] || ''}
                set={(value) => change({ [k]: value })}
                options={distinct(cases.map((c) => c[k]))}
                all={['All types', 'All statuses', 'All jurisdictions', 'All courts'][i]}
              />
            ))}
            <Range value={filter} set={(range) => change({ start: '', end: '', ...range })} />
            {Object.keys(filter).length > 0 && (
              <button
                onClick={() => change(Object.fromEntries(Object.keys(filter).map((k) => [k, ''])))}
              >
                Reset
              </button>
            )}
          </div>
          {filter.start > filter.end && filter.end ? (
            <Empty>Choose an end date on or after the start date.</Empty>
          ) : (
            <CaseTable key={params.toString()} rows={rows} />
          )}
        </>
      )}
    </>
  )
}
export function Evidence({ id }) {
  const { nodes, usage } = useWorkspace()
  const [q, setQ] = useState('')
  const [type, setType] = useState('')
  const [choice, setChoice] = useState(nodes.Evidence.find((n) => n.row.EvidenceID === Number(id)))
  const filtered = nodes.Evidence.filter(
    (n) =>
      (!type || n.row.EvidenceType === type) &&
      match(
        [n.label, ...Object.values(n.row), ...(usage.get(n) || []).map((c) => c.CaseNumber)].join(' '),
        q,
      ),
  )
  const rows = filtered.map((n) => ({
    Exhibit: n.label,
    Cases: usage
      .get(n)
      ?.map((c) => c.CaseNumber)
      .join(', '),
    CollectionDate: n.row.CollectionDate,
    CollectionLocation: n.row.CollectionLocation,
    Exams: n.children.filter((a) => a.table === 'ForensicExaminations').length,
  }))
  return (
    <>
      <Heading title="Evidence" sub={rows.length === 1 ? '1 exhibit' : rows.length + ' exhibits'}>
        <Csv name="evidence" rows={rows} />
      </Heading>
      <div className="filters">
        <SearchField placeholder="Search exhibits, cases or locations" value={q} onChange={setQ} />
        <Select
          value={type}
          set={setType}
          label="Evidence type"
          options={distinct(nodes.Evidence.map((e) => e.row.EvidenceType))}
          all="All types"
        />
      </div>
      <section className="panel">
        <Table rows={rows} key={q + type} onSelect={(r) => setChoice(filtered[rows.indexOf(r)])} />
      </section>
      {choice && <Inspector node={choice} close={() => setChoice(null)} />}
    </>
  )
}
