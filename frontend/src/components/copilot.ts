import { useSyncExternalStore } from 'react'

/* ------------------------------------------------------------------
   NEXUS copilot engine
   One conversation shared by the floating assistant and the full page.
   Skills run locally first (navigation, how-to guides, appearance,
   live workspace answers); anything else goes to /api/v1/assistant/chat.
   ------------------------------------------------------------------ */

export type Action = { label: string; command?: any }
export type Msg = { id: string; role: 'user' | 'assistant'; content: string; steps?: string[]; actions?: Action[]; facts?: [string, string][]; source?: 'workspace' | 'guide' | 'engine' }
type WS = { id: string; name: string; industry: string }
type Ctx = { section: string; workspace: WS; workspaces: WS[]; helpText: (s: string) => string }
type State = { msgs: Msg[]; busy: boolean; phase: string }

let ctx: Ctx = { section: 'Overview', workspace: { id: '', name: 'your workspace', industry: '' }, workspaces: [], helpText: () => '' }
export const setCopilotContext = (c: Ctx) => { ctx = c }

/* ---------- store ---------- */
let state: State = { msgs: [], busy: false, phase: '' }
let loadedFor = ''
const subs = new Set<() => void>()
const emit = () => { state = { ...state }; subs.forEach(f => f()) }
const key = () => 'nexus_copilot_session'
function ensureLoaded() {
  const k = key(); if (loadedFor === k) return
  loadedFor = k
  try { state = { msgs: JSON.parse(sessionStorage.getItem(k) || '[]'), busy: false, phase: '' } } catch { state = { msgs: [], busy: false, phase: '' } }
}
const persist = () => { try { sessionStorage.setItem(key(), JSON.stringify(state.msgs.slice(-40))) } catch { /* storage full or blocked */ } }
export function useCopilot() {
  return useSyncExternalStore(f => { subs.add(f); return () => subs.delete(f) }, () => { ensureLoaded(); return state })
}
export const resetCopilot = () => { ensureLoaded(); state = { msgs: [], busy: false, phase: '' }; persist(); emit() }

/* ---------- helpers ---------- */
const uid = () => Math.random().toString(36).slice(2, 10)
const fmt = (n: number) => n.toLocaleString('en-IN')
const pretty = (s: string) => s.replace(/[_-]+/g, ' ').replace(/^\w/, c => c.toUpperCase())
export const run = (command: any) => { if (!command) return; window.dispatchEvent(new CustomEvent('nexus:command', { detail: command })); if (command.settingsTab) window.dispatchEvent(new CustomEvent('nexus:settings-tab', { detail: { tab: command.settingsTab } })) }
const userName = () => sessionStorage.getItem('nexus_display_name') || ''

/* live snapshot (cached for 30s) */
type Snap = { summary: any; kpis: any; docs: any[]; audit: any[]; at: number; org: string }
let snap: Snap | null = null
async function snapshot(): Promise<Snap> {
  const org = sessionStorage.getItem('nexus_org') || '', token = sessionStorage.getItem('nexus_token') || ''
  if (snap && snap.org === org && Date.now() - snap.at < 30000) return snap
  const h = { Authorization: `Bearer ${token}`, 'X-Organization-ID': org }
  const get = (p: string) => fetch(p, { headers: h }).then(r => (r.ok ? r.json() : null)).catch(() => null)
  const [summary, kpis, docs, audit] = await Promise.all([get('/api/v1/industry-data/summary'), get('/api/v1/industry-data/kpis'), get('/api/v1/documents'), get('/api/v1/audit-logs?limit=6')])
  snap = { summary, kpis, docs: docs?.items || [], audit: audit?.items || [], at: Date.now(), org }
  return snap
}

/* ---------- vocabulary ---------- */
const SECTIONS: [string, RegExp][] = [
  ['Overview', /\b(overview|home|start page)\b/], ['Documents', /\b(documents?|files?|uploads?)\b/], ['Knowledge base', /\b(knowledge( base)?|kb)\b/],
  ['Research', /\bresearch\b/], ['Collections', /\bcollections?\b/], ['Data sources', /\b(data sources?|connectors?|connections?)\b/],
  ['Analytics', /\b(analytics|reports?|statistics|charts?|trends?)\b/], ['Data intelligence', /\b(data intelligence|records|datasets?)\b/],
  ['AI assistant', /\b(ai assistant|assistant page)\b/], ['Agents & workflows', /\b(agents?|workflows?|automations?)\b/],
  ['Activity', /\bactivity\b/], ['Audit Logs', /\baudit( logs?)?\b/], ['Access & security', /\b(access|security|roles?|permissions?|members?)\b/],
  ['Settings', /\b(settings?|preferences)\b/], ['About NEXUS', /\babout (nexus)?\b/],
]
const SECTION_BLURB: Record<string, string> = {
  'Overview': 'your workspace at a glance', 'Documents': 'upload and manage source files', 'Knowledge base': 'search indexed documents with citations',
  'Research': 'research briefs and source comparison', 'Collections': 'group documents and datasets', 'Data sources': 'connect and review data sources',
  'Analytics': 'statistics, trends, guided analysis and CSV reports', 'Data intelligence': 'browse and query structured records', 'AI assistant': 'this conversation, full screen',
  'Agents & workflows': 'agents and automations', 'Activity': 'recent workspace activity', 'Audit Logs': 'a record of sensitive actions', 'Access & security': 'members, roles and permissions',
  'Settings': 'assistant, integrations, notifications and appearance', 'About NEXUS': 'what NEXUS is',
}
const NAV_VERB = /\b(open|go to|goto|take me to|show( me)?|navigate( to)?|switch to|visit|bring up|launch)\b/

export const SUGGESTIONS: Record<string, string[]> = {
  'Overview': ['Summarise this workspace', 'What changed recently?', 'How do I upload a document?'],
  'Documents': ['How do I upload a document?', 'How many documents do we have?', 'Where do I search them?'],
  'Knowledge base': ['How does search work?', 'List my documents', 'Open Documents'],
  'Analytics': ['Which entity has the most records?', 'How do I export a report?', 'Explain this page'],
  'Data intelligence': ['How do I import a dataset?', 'What is the total value?', 'Explain this page'],
  'Data sources': ['How do I import a dataset?', 'Explain this page', 'Open Data intelligence'],
  'Settings': ['Change accent to blue', 'Use compact layout', 'Explain this page'],
  _: ['What can you do?', 'Summarise this workspace', 'Explain this page'],
}

const GUIDES: { test: RegExp; title: string; steps: string[]; actions: Action[] }[] = [
  { test: /\b(upload|add|attach)\b.*\b(document|file|pdf|docx)|\bhow.*upload/, title: 'Uploading a document', steps: ['Open Documents from the sidebar.', 'Drop a file on the upload area or choose it from your computer. PDF, DOCX, XLSX, PPTX, CSV and TXT are supported, up to 50 MB.', 'Optionally type a collection name, then press Upload document.', 'Wait for the status to change from Processing to Indexed. After that the content is searchable in Knowledge base.'], actions: [{ label: 'Open Documents', command: { section: 'Documents' } }] },
  { test: /\b(import|load|add)\b.*\b(dataset|data set|csv|data|spreadsheet)|\bhow.*import/, title: 'Importing a dataset', steps: ['Open Data intelligence.', 'Find the Import your own dataset panel and choose your file.', 'Review the profile it generates, then confirm Import dataset.', 'Your records appear in the record explorer and in Analytics → Statistics.'], actions: [{ label: 'Open Data intelligence', command: { section: 'Data intelligence' } }] },
  { test: /\b(search|find|look up|query)\b.*\b(document|knowledge|policy|file)|\bhow.*(search|knowledge)/, title: 'Searching your knowledge', steps: ['Open Knowledge base.', 'Type a question or keywords in the search box.', 'Open a result to see the passage and the document it came from.', 'If nothing is indexed yet, upload documents first and wait for them to finish processing.'], actions: [{ label: 'Open Knowledge base', command: { section: 'Knowledge base' } }, { label: 'Open Documents', command: { section: 'Documents' } }] },
  { test: /\b(export|download|csv|report)\b/, title: 'Exporting a report', steps: ['Open Analytics and choose the Reports tab.', 'Pick the export you need: records by entity, status summary, document inventory or recent audit events.', 'Press CSV. The file is generated in your browser from live data.'], actions: [{ label: 'Open Analytics', command: { section: 'Analytics' } }] },
  { test: /\b(switch|change|another|different)\b.*\b(workspace|company|organi[sz]ation)|\bhow.*switch/, title: 'Switching workspace', steps: ['Click the workspace card at the top of the sidebar.', 'Choose another company. Data, charts and this conversation follow the active workspace.', 'Or tell me, for example, “switch to TechNova”.'], actions: [] },
  { test: /\b(shortcut|hotkey|keyboard)\b/, title: 'Keyboard shortcuts', steps: ['Ctrl + K (⌘ K on Mac) opens global search.', 'Esc closes menus, search and this assistant.', 'Enter sends a message here; Shift + Enter adds a new line.'], actions: [] },
  { test: /\b(invite|add)\b.*\b(user|member|teammate)|\b(role|permission)s?\b.*\b(change|assign|manage)|\bhow.*(access|role)/, title: 'Managing access', steps: ['Open Access & security.', 'Review members and their roles for the active workspace.', 'Sensitive actions are recorded in Audit Logs.'], actions: [{ label: 'Open Access & security', command: { section: 'Access & security' } }, { label: 'Open Audit Logs', command: { section: 'Audit Logs' } }] },
  { test: /\b(create|build|make|set up)\b.*\b(agent|workflow|automation)/, title: 'Creating an agent', steps: ['Open Agents & workflows.', 'Choose Create agent and give it a name and purpose.', 'Enable it, then review its runs from the same page.'], actions: [{ label: 'Open Agents & workflows', command: { section: 'Agents & workflows' } }] },
]

/* ---------- skills ---------- */
type Reply = Omit<Msg, 'id' | 'role'>
const reply = (content: string, extra: Partial<Reply> = {}): Reply => ({ content, source: 'guide', ...extra })

function matchWorkspace(q: string): WS | undefined {
  return ctx.workspaces.find(w => q.includes(w.name.toLowerCase()) || q.includes(w.id.toLowerCase()) || q.includes(w.name.split(' ')[0].toLowerCase()))
}

async function skills(raw: string): Promise<Reply | null> {
  const q = raw.toLowerCase().trim().replace(/[?!.]+$/g, '')
  const name = userName()

  // small talk
  if (/^(hi|hello|hey|hii+|good (morning|afternoon|evening)|namaste)\b/.test(q)) return reply(`Hello${name ? ` ${name}` : ''}. I'm Nex, your NEXUS copilot. I can open any section, explain what you're looking at, walk you through tasks and read figures from ${ctx.workspace.name}. What would you like to do?`, { actions: [{ label: 'Summarise this workspace' }, { label: 'What can you do?' }] })
  if (/^(thanks|thank you|thx|great|perfect|cool|nice)\b/.test(q)) return reply('Any time. Ask if you want to go further.')
  if (/\b(who are you|your name|what are you)\b/.test(q)) return reply("I'm Nex, the NEXUS copilot. I work inside this workspace: I can navigate, explain screens, guide you through tasks and answer questions from your records and documents. For open-ended questions beyond that I use the NEXUS assistant service when it's connected.")
  if (/\b(what can you do|help me|capabilities|what do you do|^help$)\b/.test(q)) return reply('Here is what I can do right now:', {
    steps: ['Open any section: “open analytics”, “take me to documents”.', 'Explain the current page: “explain this page”.', 'Guide you through tasks: “how do I upload a document?”, “how do I export a report?”.', `Read live figures from ${ctx.workspace.name}: “how many records?”, “list my documents”, “recent activity”.`, 'Change the interface: “accent blue”, “compact layout”, “switch to TechNova”.'],
    actions: [{ label: 'Summarise this workspace' }, { label: 'Explain this page' }],
  })

  // date and time (browser clock, so it is right for the person asking)
  if (/\b(what day is it|what day is today|what('s| is) (today's |the )?date|what time is it|current (date|time)|today's date)\b/.test(q)) {
    const now = new Date()
    return reply(`It's ${now.toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}, ${now.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })} on your device clock.`)
  }

  // workspace switch
  const ws = matchWorkspace(q)
  if (ws && (NAV_VERB.test(q) || /\bworkspace|company\b/.test(q)) && ws.id !== ctx.workspace.id) {
    const map = JSON.parse(sessionStorage.getItem('nexus_org_map') || '{}')
    if (!map[ws.id]) return reply(`${ws.name} isn't assigned to this account, so I can't switch to it.`)
    sessionStorage.setItem('nexus_org', map[ws.id]); window.dispatchEvent(new CustomEvent('nexus:workspace-changed', { detail: { id: ws.id, name: ws.name } }))
    return reply(`Switched to ${ws.name}. Data and charts now reflect that workspace.`, { actions: [{ label: 'Summarise this workspace' }] })
  }

  // date and time (from the user's own device)
  if (/\b(what('?s| is)( the)? (date|day|time)|today'?s date|what day is (it|today)|current (date|time)|what time is it)\b/.test(q)) {
    const now = new Date(), day = now.toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
    return /time/.test(q) ? reply(`It's ${now.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })} on ${day}, by your device clock.`) : reply(`Today is ${day}.`)
  }

  // appearance: NEXUS has one theme; accent colour and density can change
  if (/\b(dark|light)\b.*\b(mode|theme)\b|\b(mode|theme)\b.*\b(dark|light)\b/.test(q)) return reply('NEXUS now has a single look, so there is no dark or light switch. I can change the highlight colour or the layout density if you like.', { actions: [{ label: 'Change accent to blue' }, { label: 'Use compact layout' }] })
  const acc = q.match(/\b(blue|violet|purple|green|lime|amber|gold|yellow)\b/)
  if (acc && /\b(accent|colou?r|highlight)\b/.test(q)) { const a = ({ purple: 'violet', gold: 'amber', yellow: 'amber', lime: 'green' } as Record<string, string>)[acc[1]] || acc[1]; run({ accent: a }); return reply(`Highlight colour changed to ${a === 'green' ? 'lime' : a}.`) }
  if (/\b(compact|spacious|comfortable)\b/.test(q) && /\b(layout|density|view|mode)\b/.test(q)) { const density = /compact/.test(q) ? 'compact' : /spacious/.test(q) ? 'spacious' : 'comfortable'; run({ density }); return reply(`Layout set to ${density}.`) }
  if (/\b(appearance|customi[sz]e)\b/.test(q)) { run({ section: 'Settings', settingsTab: 'Appearance' }); return reply('Opening appearance settings.') }

  // guides
  for (const g of GUIDES) if (g.test.test(q)) return reply(g.title + ':', { steps: g.steps, actions: g.actions })

  // this page
  if (/\b(this page|where am i|explain( this)?|what is this|what does this)\b/.test(q)) return reply(ctx.helpText(ctx.section) || `${ctx.section}: ${SECTION_BLURB[ctx.section] || ''}`, { actions: SUGGESTIONS[ctx.section]?.slice(0, 2).map(label => ({ label })) })

  // live data
  const wantsData = /\b(how many|count|total|largest|biggest|most|summar(y|ise|ize)|status|overview of|list|latest|recent|what changed|what happened|activity|value|worth|relationships?)\b/.test(q)
  if (wantsData) {
    state.phase = 'Reading workspace data'; emit()
    const s = await snapshot()
    const types: { type: string; count: number }[] = [...(s.summary?.record_types || [])].sort((a, b) => b.count - a.count)
    const total = s.summary?.total_records || 0
    if (/\b(document|file)s?\b/.test(q) && /\b(how many|count|list|latest|recent|show)\b/.test(q)) {
      if (!s.docs.length) return reply(`There are no documents in ${ctx.workspace.name} yet.`, { source: 'workspace', actions: [{ label: 'Upload a document', command: { section: 'Documents' } }] })
      return reply(`${ctx.workspace.name} has ${s.docs.length} document${s.docs.length === 1 ? '' : 's'}:`, { source: 'workspace', facts: s.docs.slice(0, 6).map((d: any) => [d.filename || d.name, pretty(d.status || 'stored')] as [string, string]), actions: [{ label: 'Open Documents', command: { section: 'Documents' } }] })
    }
    if (/\b(recent|latest|what changed|what happened|activity)\b/.test(q)) {
      if (!s.audit.length) return reply('No activity has been recorded for this workspace yet.', { source: 'workspace' })
      return reply('Latest recorded activity:', { source: 'workspace', facts: s.audit.slice(0, 6).map((a: any) => [pretty(String(a.action).replace(/\./g, ' ')), new Date(a.created_at).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })] as [string, string]), actions: [{ label: 'Open Activity', command: { section: 'Activity' } }] })
    }
    if (/\b(value|worth|amount|financial)\b/.test(q)) {
      const v = s.kpis?.financial_value_total
      return v ? reply(`Amount fields across ${ctx.workspace.name}'s records add up to ₹${fmt(Math.round(v))} (${v >= 1e7 ? (v / 1e7).toFixed(2) + ' Cr' : (v / 1e5).toFixed(2) + ' L'}). The dataset is synthetic.`, { source: 'workspace' }) : reply('No monetary fields were found in this workspace.', { source: 'workspace' })
    }
    if (/\b(largest|biggest|most|which entity|top)\b/.test(q) || /\bhow many\b.*\b(records?|entities|types)\b/.test(q) || /\b(records?|relationships?)\b/.test(q)) {
      if (!total) return reply('No structured records are loaded for this workspace yet.', { source: 'workspace', actions: [{ label: 'Open Data intelligence', command: { section: 'Data intelligence' } }] })
      return reply(`${ctx.workspace.name} holds ${fmt(total)} records across ${types.length} entity types, with ${fmt(s.summary.total_relationships || 0)} relationships. ${pretty(types[0].type)} is the largest at ${fmt(types[0].count)}.`, { source: 'workspace', facts: types.slice(0, 6).map(t => [pretty(t.type), fmt(t.count)] as [string, string]), actions: [{ label: 'Open Analytics', command: { section: 'Analytics' } }] })
    }
    if (/\b(summar|overview of|status|what.s in)\b/.test(q)) {
      return reply(`Here is ${ctx.workspace.name} right now:`, { source: 'workspace', facts: [['Structured records', total ? fmt(total) : 'None loaded'], ['Entity types', String(types.length)], ['Relationships', fmt(s.summary?.total_relationships || 0)], ['Documents', String(s.docs.length)], ['Recorded value', s.kpis?.financial_value_total ? `₹${(s.kpis.financial_value_total / 1e7).toFixed(2)} Cr` : '—']], actions: [{ label: 'Open Analytics', command: { section: 'Analytics' } }, { label: 'Recent activity' }] })
    }
  }

  // navigation
  if (NAV_VERB.test(q) || /^[a-z &]{3,24}$/.test(q)) {
    const hit = SECTIONS.find(([, re]) => re.test(q))
    if (hit) { run({ section: hit[0] }); return reply(`Opening ${hit[0]}: ${SECTION_BLURB[hit[0]]}.`, { actions: SUGGESTIONS[hit[0]]?.slice(0, 2).map(label => ({ label })) }) }
  }
  return null
}

/* ---------- public API ---------- */
export async function ask(prompt: string) {
  ensureLoaded()
  const text = prompt.trim(); if (!text || state.busy) return
  const history = state.msgs.slice(-10).map(({ role, content }) => ({ role, content }))
  state.msgs = [...state.msgs, { id: uid(), role: 'user', content: text }]; state.busy = true; state.phase = 'Thinking'; emit()
  const started = Date.now()
  let out: Reply | null = null
  try { out = await skills(text) } catch { out = null }
  if (!out) {
    state.phase = 'Asking the NEXUS assistant service'; emit()
    const token = sessionStorage.getItem('nexus_token') || '', org = sessionStorage.getItem('nexus_org') || ''
    try {
      const r = await fetch('/api/v1/assistant/chat', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}`, 'X-Organization-ID': org }, body: JSON.stringify({ message: text, history, display_name: userName() }) })
      const d = await r.json(); if (!r.ok) throw new Error(d.detail || 'failed')
      out = { content: d.answer, actions: d.actions || [], source: 'engine' }
    } catch {
      out = reply("I couldn't match that to something I can do, and the assistant service isn't reachable right now. I can open sections, explain pages, walk you through tasks and read figures from this workspace. Try one of these:", { actions: (SUGGESTIONS[ctx.section] || SUGGESTIONS._).map(label => ({ label })) })
    }
  }
  const wait = 450 - (Date.now() - started); if (wait > 0) await new Promise(r => setTimeout(r, wait))
  state.msgs = [...state.msgs, { id: uid(), role: 'assistant', ...out }]; state.busy = false; state.phase = ''; persist(); emit()
}
