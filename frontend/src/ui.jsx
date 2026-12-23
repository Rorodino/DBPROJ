import React, { useEffect, useState, useRef, useContext, createContext } from 'react'
import {
  Bookmark,
  ChevronRight,
  ChevronLeft,
  CalendarDays,
  ChevronDown,
  Search,
  X,
  Download,
  ArrowUpDown,
} from 'lucide-react'
import { date, exportCsv, human } from './records'

export const Workspace = createContext()
export const useWorkspace = () => useContext(Workspace)
export function useRequest(url) {
  const [state, set] = useState({})
  useEffect(() => {
    const controller = new AbortController()
    if (url)
      fetch(url, { signal: controller.signal })
        .then(async (res) => {
          const data = await res.json()
          if (!res.ok) throw Error(data.error)
          set({ url, data })
        })
        .catch((err) => {
          if (!controller.signal.aborted) set({ url, error: err.message })
        })
    return () => controller.abort()
  }, [url])
  return state.url === url ? state : {}
}
export function Heading({ title, sub, children }) {
  return (
    <div className="heading">
      <div>
        <h1>{title}</h1>
        {sub && <p>{sub}</p>}
      </div>
      <div className="actions">{children}</div>
    </div>
  )
}
export function Modal({ children, close }) {
  const ref = useRef()
  useEffect(() => {
    ref.current.showModal()
  }, [])
  return (
    <dialog
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <div className="dialogContent">
        <button className="icon close" aria-label="Close" onClick={close}>
          <X />
        </button>
        {children}
      </div>
    </dialog>
  )
}
export function SearchField({ value, onChange, placeholder, autoFocus }) {
  return (
    <label className="search">
      <Search />
      <input
        autoFocus={autoFocus}
        type="search"
        aria-label={placeholder}
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  )
}
export function Select({ value, set, options, label, all }) {
  return (
    <label className="select">
      <select value={value} aria-label={label} onChange={(e) => set(e.target.value)}>
        {all && <option value="">{all}</option>}
        {options.map((o) => (
          <option key={o.value ?? o} value={o.value ?? o}>
            {o.label ?? o}
          </option>
        ))}
      </select>
      <ChevronDown size={15} />
    </label>
  )
}
export function Range({ value, set }) {
  const [open, toggle] = useState(false)
  const { start, end } = value
  const [invalid, setInvalid] = useState(false)
  const caption =
    start || end
      ? (start ? date(start) : 'Start') + ' – ' + (end ? date(end) : 'Present')
      : 'All filing dates'
  return (
    <>
      <button
        onClick={() => {
          setInvalid(false)
          toggle(true)
        }}
      >
        <CalendarDays />
        {caption}
        <ChevronDown size={15} />
      </button>
      {open && (
        <Modal close={() => toggle(false)}>
          <h2>Filter by filing date</h2>
          <form
            onSubmit={(e) => {
              e.preventDefault()
              const dates = Object.fromEntries(new FormData(e.currentTarget))
              if (dates.start && dates.end && dates.end < dates.start) return setInvalid(true)
              set(dates)
              toggle(false)
            }}
          >
            <div className="filters">
              <label>
                From
                <input name="start" type="date" defaultValue={start} />
              </label>
              <label>
                Through
                <input name="end" type="date" defaultValue={end} />
              </label>
            </div>
            {invalid && <p role="alert">Choose an end date on or after the start date.</p>}
            <div className="actions">
              <button
                type="button"
                onClick={() => {
                  set({})
                  toggle(false)
                }}
              >
                Clear dates
              </button>
              <button className="primary">Apply dates</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  )
}
export function Save({ id }) {
  const { saved, save } = useWorkspace()
  const active = saved.includes(id)
  return (
    <button
      className={'icon save ' + (active ? 'selected' : '')}
      aria-label={active ? 'Remove from saved cases' : 'Save case'}
      title={active ? 'Remove from saved cases' : 'Save case'}
      onClick={(e) => {
        e.stopPropagation()
        save(id)
      }}
    >
      <Bookmark fill={active ? 'currentColor' : 'none'} />
    </button>
  )
}
export function Pager({ total, page, set, size = 12 }) {
  return (
    <div className="pager">
      <span>
        {page * size + 1}–{Math.min(total, (page + 1) * size)} of {total}
      </span>
      <button className="icon" disabled={!page} aria-label="Previous page" onClick={() => set(page - 1)}>
        <ChevronLeft />
      </button>
      <button
        className="icon"
        disabled={(page + 1) * size >= total}
        aria-label="Next page"
        onClick={() => set(page + 1)}
      >
        <ChevronRight />
      </button>
    </div>
  )
}
export function Empty({ children }) {
  return <p className="empty">{children}</p>
}
export function Csv({ name, rows, columns }) {
  return (
    <button disabled={!rows.length} onClick={() => exportCsv(name, rows, columns)}>
      <Download />
      Export CSV
    </button>
  )
}
export function SortHeader({ col, order, set, children }) {
  return (
    <th aria-sort={order.key === col ? (order.desc ? 'descending' : 'ascending') : 'none'}>
      <button
        className="plain"
        onClick={() => set({ key: col, desc: order.key === col && !order.desc })}
      >
        {children}
        {order.key === col ? order.desc ? ' ↓' : ' ↑' : <ArrowUpDown size={12} />}
      </button>
    </th>
  )
}
export function sorted(rows, { key, desc }) {
  if (!key) return rows
  return [...rows].sort((a, b) => {
    const x = a[key],
      y = b[key]
    const order =
      typeof x === 'number' && typeof y === 'number'
        ? x - y
        : String(x ?? '').localeCompare(String(y ?? ''), 'en', { numeric: true })
    return order * (desc ? -1 : 1)
  })
}
export function Table({ rows, columns = Object.keys(rows[0] || {}), onSelect }) {
  const { caseMap, cases } = useWorkspace()
  const [selected, select] = useState(null)
  const inspect = onSelect || select
  const [page, setPage] = useState(0)
  const [order, setOrder] = useState({})
  const current = Math.min(page, Math.max(0, Math.ceil(rows.length / 12) - 1))
  if (!rows.length) return <Empty>No matching records.</Empty>
  return (
    <>
      <div className="scroll">
        <table className="dataTable">
          <thead>
            <tr>
              <th aria-label="Details" />
              {columns.map((col) => (
                <SortHeader key={col} col={col} order={order} set={setOrder}>
                  {human(col)}
                </SortHeader>
              ))}
            </tr>
          </thead>
          <tbody>
            {sorted(rows, order)
              .slice(current * 12, current * 12 + 12)
              .map((row, i) => (
                <tr key={i} onClick={() => inspect(row)} className="clickable">
                  <td>
                    <button className="icon" aria-label="Inspect row">
                      <ChevronRight />
                    </button>
                  </td>
                  {columns.map((col, j) => {
                    const val = row[col]
                    const linked =
                      col === 'CaseNumber'
                        ? cases.find((c) => c.CaseNumber === val)
                        : col.endsWith('CaseID')
                          ? caseMap.get(val)
                          : null
                    const shown =
                      typeof val === 'number' && !Number.isInteger(val)
                        ? Number(val.toFixed(3))
                        : (val ?? '—')
                    return (
                      <td key={col}>
                        {linked ? (
                          <a onClick={(e) => e.stopPropagation()} href={'#/cases/' + linked.CaseID}>
                            {shown}
                          </a>
                        ) : onSelect && j === 0 ? (
                          <button className="plain link">{shown}</button>
                        ) : (
                          shown
                        )}
                      </td>
                    )
                  })}
                </tr>
              ))}
          </tbody>
        </table>
      </div>
      {rows.length > 12 && <Pager total={rows.length} page={current} set={setPage} />}
      {selected && (
        <Modal close={() => select(null)}>
          <h2>Result details</h2>
          <dl>
            {columns.map((col) => (
              <React.Fragment key={col}>
                <dt>{human(col)}</dt>
                <dd>{selected[col] ?? '—'}</dd>
              </React.Fragment>
            ))}
          </dl>
          {selected.CaseNumber && (
            <a href={'#/cases/' + cases.find((c) => c.CaseNumber === selected.CaseNumber)?.CaseID}>
              Open case <ChevronRight />
            </a>
          )}
          {selected.EvidenceID && (
            <a href={'#/evidence/' + selected.EvidenceID}>
              Inspect evidence <ChevronRight />
            </a>
          )}
        </Modal>
      )}
    </>
  )
}
