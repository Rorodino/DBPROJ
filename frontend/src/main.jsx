import React, { useState, useEffect, useMemo } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Scale,
  LayoutDashboard,
  FolderOpen,
  Package,
  Bookmark,
  ChartColumn,
  Database,
  Search,
  PanelLeft,
  ChevronRight,
  CircleHelp,
  BookOpenText,
  LibraryBig,
  ArrowUpRight,
} from 'lucide-react'
import { Workspace, useWorkspace, useRequest, Modal, SearchField, Empty } from './ui'
import { makeRecords, match } from './records'
import { Dashboard } from './dashboard'
import { Explorer, Evidence } from './explorer'
import { Library, Report, suggest } from './reports'
import { CaseFile } from './file'
import './style.css'

const pages = {
  dashboard: ['Dashboard', LayoutDashboard],
  cases: ['Case explorer', FolderOpen],
  evidence: ['Evidence', Package],
  queries: ['Query library', LibraryBig],
  analytics: ['Analytics', ChartColumn],
  saved: ['Saved cases', Bookmark],
}
function SearchDialog({ close }) {
  const { cases, nodes } = useWorkspace()
  const [q, set] = useState('')
  const questions = suggest(q).slice(0, 5)
  const results = cases.filter((c) => match(c.search, q)).slice(0, 5)
  const exhibits = nodes.Evidence.filter((n) =>
    match([n.label, ...Object.values(n.row)].join(' '), q),
  ).slice(0, 4)
  return (
    <Modal close={close}>
      <h2>Search workspace</h2>
      <SearchField
        autoFocus
        value={q}
        onChange={set}
        placeholder="Search cases, evidence or questions"
      />
      {!q ? (
        <>
          <h3>Demonstration cases</h3>
          {[1, 2, 3, 4, 5]
            .map((id) => cases.find((c) => c.CaseID === id))
            .filter(Boolean)
            .map((c) => (
              <a className="result" key={c.CaseID} href={'#/cases/' + c.CaseID} onClick={close}>
                {c.CaseNumber} · {c.matter}
                <ChevronRight />
              </a>
            ))}
        </>
      ) : (
        <>
          {questions.length > 0 && <h3>Query library</h3>}
          {questions.map((item) => (
            <a className="result" key={item.id} href={'#/queries/' + item.id} onClick={close}>
              Q{item.id} · {item.title}
              <ArrowUpRight />
            </a>
          ))}
          {results.length > 0 && <h3>Cases</h3>}
          {results.map((c) => (
            <a className="result" key={c.CaseID} href={'#/cases/' + c.CaseID} onClick={close}>
              {c.CaseNumber} · {c.matter}
              <ChevronRight />
            </a>
          ))}
          {exhibits.length > 0 && <h3>Evidence</h3>}
          {exhibits.map((n) => (
            <a className="result" key={n.id} href={'#/evidence/' + n.row.EvidenceID} onClick={close}>
              {n.label} · {n.row.CollectionLocation}
              <ChevronRight />
            </a>
          ))}
          {!questions.length && !results.length && !exhibits.length && (
            <Empty>No matching records or questions.</Empty>
          )}
        </>
      )}
    </Modal>
  )
}
function Guide({ close }) {
  const { source } = useWorkspace()
  return (
    <Modal close={close}>
      <h2>About Docket</h2>
      <p>
        Explore the fictional judicial proceedings and forensic evidence database by Brandon Chang and
        Rohit Satish.
      </p>
      <h3>Explore a case</h3>
      <p>
        Open{' '}
        <a href="#/cases/1" onClick={close}>
          the homicide demonstration
        </a>{' '}
        to inspect parties, compare testimony, follow physical evidence and review rulings. Select
        records for details and links. Bookmarks stay in this browser.
      </p>
      <h3>Ask a question</h3>
      <p>
        Use search or press ⌘ K or Ctrl K. Plain-English keywords rank the 26 prepared SQL queries.
        Select a result to run it and inspect the returned rows.
      </p>
      <h3>Data source · {source}</h3>
      <p>
        {source === 'MySQL'
          ? 'Connected using the project’s MySQL settings. Refresh to retrieve changes.'
          : 'The server loads the project SQL files into memory using SQLite. Restart the server after changing the files.'}{' '}
        The simulation uses aggregate Baltimore police and Bureau of Justice Statistics inputs. Outcomes
        describe fictional records only.
      </p>
      <p>
        Dashboard sparklines group records by case filing month. Participants count distinct people.
        Exhibits linked to multiple cases count once per selection.
      </p>
    </Modal>
  )
}
function App() {
  const { data, error } = useRequest('/api/records')
  const records = useMemo(() => data && makeRecords(data), [data])
  const [route, navigate] = useState(location.hash)
  const [modal, show] = useState(null)
  const [menu, toggle] = useState(false)
  const [saved, setSaved] = useState(() => JSON.parse(localStorage.getItem('docket-saved') || '[]'))
  useEffect(() => {
    function change() {
      navigate(location.hash)
      toggle(false)
      show(null)
    }
    function shortcut(e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        show('search')
      }
    }
    window.addEventListener('hashchange', change)
    window.addEventListener('keydown', shortcut)
    return () => {
      window.removeEventListener('hashchange', change)
      window.removeEventListener('keydown', shortcut)
    }
  }, [])
  const [path, query] = route.slice(2).split('?')
  const [section, id, tab] = path.split('/')
  const params = new URLSearchParams(query)
  const page = Object.hasOwn(pages, section) ? section : 'dashboard'
  useEffect(() => {
    window.scrollTo(0, 0)
    document.title = pages[page][0] + ' · Docket'
  }, [path])
  if (error)
    return (
      <Empty>
        {error} <button onClick={() => location.reload()}>Retry</button>
      </Empty>
    )
  if (!records) return <Empty>Opening judicial records…</Empty>
  function save(id) {
    const values = saved.includes(id) ? saved.filter((x) => x !== id) : [...saved, id]
    setSaved(values)
    localStorage.setItem('docket-saved', JSON.stringify(values))
  }
  const close = () => show(null)
  return (
    <Workspace.Provider value={{ ...records, saved, save }}>
      <div className={'app ' + (menu ? 'toggled' : '')}>
        {menu && <button aria-label="Close menu" className="shade" onClick={() => toggle(false)} />}
        <aside>
          <a className="brand" href="#/dashboard">
            <Scale />
            Docket
          </a>
          <nav>
            {Object.entries(pages).map(([slug, [label, Icon]], i) => (
              <React.Fragment key={slug}>
                {i === 0 && <h4>Workspace</h4>}
                {i === 5 && <h4>Personal</h4>}
                <a
                  className={page === slug ? 'active' : ''}
                  href={'#/' + slug}
                  onClick={() => toggle(false)}
                >
                  <Icon />
                  {label}
                  {slug === 'queries' && <span>26</span>}
                  {slug === 'saved' && saved.length > 0 && <span>{saved.length}</span>}
                </a>
              </React.Fragment>
            ))}
          </nav>
          <div className="sideBottom">
            <button onClick={() => show('guide')}>
              <BookOpenText />
              Project guide
            </button>
            <div className="connection">
              <Database />
              <div>
                {records.source}
                <small>
                  <i />
                  Connected
                </small>
              </div>
            </div>
          </div>
        </aside>
        <div className="workspace">
          <header>
            <button aria-label="Toggle navigation" onClick={() => toggle(!menu)} className="icon">
              <PanelLeft />
            </button>
            <button className="openSearch" onClick={() => show('search')}>
              <Search />
              <span>Search cases, evidence, queries…</span>
              <kbd>⌘ K</kbd>
            </button>
            <span className="synthetic">
              <i />
              Synthetic dataset
            </span>
            <button className="icon" aria-label="Help" onClick={() => show('guide')}>
              <CircleHelp />
            </button>
          </header>
          <main>
            {page === 'dashboard' && <Dashboard />}
            {(page === 'cases' || page === 'saved') &&
              (id ? (
                <CaseFile key={id} id={id} tab={tab} />
              ) : (
                <Explorer params={params} bookmarks={page === 'saved'} />
              ))}
            {page === 'evidence' && <Evidence key={id} id={id} />}
            {page === 'queries' && (id ? <Report key={id} id={id} /> : <Library params={params} />)}
            {page === 'analytics' && <Report key={id} id={id || 'A01'} analysis />}
          </main>
        </div>
      </div>
      {modal === 'search' && <SearchDialog close={close} />}
      {modal === 'guide' && <Guide close={close} />}
    </Workspace.Provider>
  )
}
createRoot(document.getElementById('root')).render(<App />)
