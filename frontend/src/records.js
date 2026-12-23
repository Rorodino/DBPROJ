export const human = (name) => name.replace(/([a-z0-9])([A-Z])/g, '$1 $2')
export const title = (text) =>
  /^[^a-z]+$/.test(text) ? text.toLowerCase().replace(/\b[a-z]/g, (x) => x.toUpperCase()) : text
export const date = (value) =>
  value
    ? new Date(value.slice(0, 10) + 'T00:00:00').toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
      })
    : '—'
export const distinct = (values) => [...new Set(values.filter((x) => x != null))].sort()
export const within = (row, range) =>
  (!range.start || row.FilingDate >= range.start) && (!range.end || row.FilingDate <= range.end)
export const match = (text, search) =>
  search
    .toLowerCase()
    .split(/\s+/)
    .every((word) => text.toLowerCase().includes(word))

function label(table, r) {
  switch (table) {
    case 'People':
      return r.FirstName + ' ' + r.LastName
    case 'Cases':
      return r.CaseNumber
    case 'Evidence':
      return r.EvidenceType + ' #' + r.EvidenceID
    case 'ForensicExaminations':
      return r.ExamType + ' #' + r.ExamID
    case 'ChainOfCustody':
      return 'Transfer #' + r.CustodyID
    case 'EvidenceUsage':
      return r.UsageType + ' #' + r.EvidenceID
    case 'CaseIncidents':
      return 'Incident #' + r.IncidentID
    case 'MotionEvidence':
      return 'Exhibit #' + r.EvidenceID
    case 'RelatedCases':
      return r.RelationshipType
  }
  const keys = [
    'CourtName',
    'LabName',
    'ParticipantRole',
    'ClaimType',
    'OffenseName',
    'SceneType',
    'PresenceSource',
    'EventDescription',
    'IncidentType',
    'StatementType',
    'HearingType',
    'MotionType',
    'VerdictType',
    'SentenceType',
    'DamageType',
    'Decision',
    'Status',
    'FindingType',
    'PresentedBy',
    'WeaponType',
    'DigitalType',
    'CommunicationType',
    'SampleType',
    'Substance',
    'CameraLocation',
    'Description',
  ]
  return title(keys.map((k) => r[k]).find(Boolean) || human(table))
}

function groupBy(nodes, field) {
  const groups = new Map()
  for (const node of nodes) {
    const key = node.row[field]
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key).push(node)
  }
  return groups
}

// Follow stored key columns, including compound participant and exhibit keys.
export function makeRecords({ tables, schema, source }) {
  const nodes = {},
    byId = new Map(),
    indexes = new Map()
  const key = (row, cols) => JSON.stringify(cols.map((k) => row[k]))
  for (const [table, rows] of Object.entries(tables)) {
    nodes[table] = rows.map((row) => {
      const id = table + ':' + key(row, schema[table].primary)
      const node = { id, table, row, label: label(table, row), parents: [], children: [] }
      byId.set(id, node)
      return node
    })
  }
  for (const [table, { links }] of Object.entries(schema)) {
    for (const { local, parent, remote } of links) {
      const name = parent + remote.join(',')
      if (!indexes.has(name))
        indexes.set(name, new Map(nodes[parent].map((n) => [key(n.row, remote), n])))
      for (const node of nodes[table]) {
        const target = indexes.get(name).get(key(node.row, local))
        if (!target) continue
        node.parents.push(target)
        target.children.push(node)
      }
    }
  }
  for (const n of nodes.CaseParticipants)
    n.label += ' · ' + n.parents.find((p) => p.table === 'People')?.label
  const cases = nodes.Cases.map((node) => {
    const { row, children } = node
    const court = node.parents[0].row
    const participants = children.filter((n) => n.table === 'CaseParticipants')
    const matters = [
      ...new Set(
        children.filter((n) => ['Charges', 'CivilClaims'].includes(n.table)).map((n) => n.label),
      ),
    ]
    const matter = matters.join(', ') || row.CaseType + ' case'
    const search = [
      ...Object.values(row),
      matter,
      court.Jurisdiction,
      court.CourtName,
      ...participants.map((n) => n.label),
    ].join(' ')
    return { ...row, ...court, node, matter, search, participants }
  }).sort((a, b) => b.FilingDate.localeCompare(a.FilingDate) || a.CaseID - b.CaseID)
  const caseMap = new Map(cases.map((c) => [c.CaseID, c]))
  const exhibits = groupBy(nodes.Evidence, 'IncidentID')
  const usage = new Map()
  for (const c of cases) {
    const evidence = new Set()
    for (const n of c.node.children) {
      if (n.table === 'CaseIncidents')
        for (const e of exhibits.get(n.row.IncidentID) || []) evidence.add(e)
      if (n.row.EvidenceID) evidence.add(byId.get('Evidence:[' + n.row.EvidenceID + ']'))
      if (n.table === 'Motions')
        for (const child of n.children) {
          if (child.table === 'MotionEvidence')
            evidence.add(child.parents.find((p) => p.table === 'Evidence'))
        }
      if (n.table === 'ExpertTestimony') {
        const exam = n.parents.find((p) => p.table === 'ForensicExaminations')
        evidence.add(exam?.parents.find((p) => p.table === 'Evidence'))
      }
    }
    evidence.delete(undefined)
    c.evidence = [...evidence]
    for (const e of evidence) {
      if (!usage.has(e)) usage.set(e, [])
      usage.get(e).push(c)
    }
  }
  return { source, nodes, cases, byId, caseMap, usage }
}

// Do not cross into other case files via shared people, courts, labs or exhibits.
export function caseFile(c) {
  const records = new Set([c.node])
  const shared = ['People', 'Courts', 'Laboratories', 'RelatedCases']
  for (const n of records) {
    for (const p of n.parents) {
      if (p.table !== 'Cases') records.add(p)
    }
    if (shared.includes(n.table)) continue
    for (const child of n.children) {
      if (child.row.CaseID && child.row.CaseID !== c.CaseID) continue
      if (child.table === 'CaseIncidents' && n !== c.node) continue
      if (child.table === 'MotionEvidence' && n.table !== 'Motions') continue
      records.add(child)
    }
  }
  return [...records]
}

export function exportCsv(name, rows, columns = Object.keys(rows[0] || {})) {
  function cell(value) {
    let text = String(value ?? '')
    if (typeof value === 'string' && /^[=+\-@\t\r]/.test(text)) text = "'" + text
    return '"' + text.replaceAll('"', '""') + '"'
  }
  const lines = [columns, ...rows.map((row) => columns.map((col) => row[col]))]
  const blob = new Blob(['\uFEFF' + lines.map((line) => line.map(cell).join(',')).join('\r\n')], {
    type: 'text/csv;charset=utf-8',
  })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = name + '.csv'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
