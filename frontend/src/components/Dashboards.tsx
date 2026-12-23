import { useEffect, useMemo, useState } from 'react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Activity, ArrowRight, ArrowUpRight, BarChart3, Building2, Database, Download, FileText, Files, Layers3, Link2, ShieldCheck, Upload, Wallet } from 'lucide-react'

/* ---------- shared helpers ---------- */
const PALETTE = ['#b9b0f2', '#1e1f22', '#d6f25b', '#8d84e6', '#9aa0aa', '#9bbd1f', '#d9d4f8']
const fmt = (n: number) => n.toLocaleString('en-IN')
const pretty = (s: string) => s.replace(/[_-]+/g, ' ').replace(/^\w/, c => c.toUpperCase())
function inr(v: number) { if (v >= 1e7) return { n: (v / 1e7).toFixed(2), u: 'Cr' }; if (v >= 1e5) return { n: (v / 1e5).toFixed(2), u: 'L' }; return { n: fmt(Math.round(v)), u: '' } }
function ago(iso?: string) {
  if (!iso) return ''
  const s = Math.max(1, (Date.now() - new Date(iso).getTime()) / 1000)
  if (s < 90) return 'just now'; if (s < 3600) return `${Math.round(s / 60)} min ago`; if (s < 86400) return `${Math.round(s / 3600)} h ago`; return `${Math.round(s / 86400)} d ago`
}
const kb = (n?: number) => n ? (n > 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`) : ''
const amountOf = (p: any): number | null => {
  if (!p || typeof p !== 'object') return null
  for (const k of Object.keys(p)) if (k.endsWith('_inr') || ['amount', 'principal', 'outstanding', 'available_balance'].includes(k)) { const v = Number(p[k]); if (Number.isFinite(v)) return v }
  return null
}
function download(name: string, rows: (string | number)[][]) {
  const csv = rows.map(r => r.map(c => `"${String(c ?? '').replace(/"/g, '""')}"`).join(',')).join('\n')
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = name; a.click(); URL.revokeObjectURL(a.href)
}
function Tip({ active, payload, label, suffix = '' }: any) {
  if (!active || !payload?.length) return null
  return <div className="nx-tip"><b>{label ?? payload[0].name}</b>{payload.map((p: any, i: number) => <div key={i}>{p.name !== label ? `${p.name}: ` : ''}<b style={{ display: 'inline' }}>{fmt(Math.round(p.value))}{suffix}</b></div>)}</div>
}

/* ---------- live workspace data ---------- */
export type Live = { loading: boolean; summary: any; kpis: any; sample: any[]; docs: any[]; audit: any[] }
export function useLiveData(): Live {
  const [s, set] = useState<Live>({ loading: true, summary: null, kpis: null, sample: [], docs: [], audit: [] })
  useEffect(() => {
    const token = sessionStorage.getItem('nexus_token') || '', org = sessionStorage.getItem('nexus_org') || ''
    if (!token || !org) { set(x => ({ ...x, loading: false })); return }
    const h = { Authorization: `Bearer ${token}`, 'X-Organization-ID': org }
    const get = (p: string) => fetch(p, { headers: h }).then(r => (r.ok ? r.json() : null)).catch(() => null)
    let dead = false
    ;(async () => {
      const [summary, kpis, docs, audit] = await Promise.all([get('/api/v1/industry-data/summary'), get('/api/v1/industry-data/kpis'), get('/api/v1/documents'), get('/api/v1/audit-logs?limit=8')])
      const types: string[] = (summary?.record_types || []).slice(0, 8).map((t: any) => t.type)
      const parts = await Promise.all(types.map(t => get(`/api/v1/industry-data/records?record_type=${encodeURIComponent(t)}&limit=60`)))
      if (!dead) set({ loading: false, summary, kpis, sample: parts.flatMap(p => p?.items || []), docs: docs?.items || [], audit: audit?.items || [] })
    })()
    return () => { dead = true }
  }, [])
  return s
}

function statusMix(sample: any[]) {
  const m: Record<string, number> = {}; sample.forEach(r => { const k = String(r.status || 'unknown'); m[k] = (m[k] || 0) + 1 })
  return Object.entries(m).map(([name, value]) => ({ name: pretty(name), key: name, value })).sort((a, b) => b.value - a.value)
}
const statusTone = (s: string) => /fail|error|flag|reject|overdue|block/i.test(s) ? 'bad' : /pend|review|process|queue|open|draft/i.test(s) ? 'warn' : 'ok'

function Stat({ icon, label, value, unit, note, tone = 'blue' }: { icon: React.ReactNode; label: string; value: string; unit?: string; note?: string; tone?: 'blue' | 'violet' | 'green' | 'amber' }) {
  return <div className="nx-card nx-stat"><div className="top"><span className="nx-chipicon" data-tone={tone}>{icon}</span><div className="lbl">{label}</div></div><div className="val">{value}{unit && <small>{unit}</small>}</div>{note && <div className="note">{note}</div>}</div>
}
function Empty({ title, children }: { title: string; children?: React.ReactNode }) { return <div className="nx-empty"><strong>{title}</strong>{children}</div> }

function Donut({ data }: { data: { name: string; value: number }[] }) {
  const total = data.reduce((a, b) => a + b.value, 0)
  return <>
    <div style={{ position: 'relative', height: 190 }}>
      <ResponsiveContainer width="100%" height="100%"><PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={58} outerRadius={84} paddingAngle={2} stroke="none">{data.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}</Pie>
        <Tooltip content={<Tip />} />
      </PieChart></ResponsiveContainer>
      <div style={{ position: 'absolute', inset: 0, display: 'grid', placeItems: 'center', pointerEvents: 'none', textAlign: 'center' }}>
        <div><div style={{ fontSize: 24, fontWeight: 650, letterSpacing: '-.03em', color: 'var(--text)' }}>{fmt(total)}</div><div style={{ fontSize: 11.5, color: 'var(--text-3)' }}>records sampled</div></div>
      </div>
    </div>
    <div className="nx-legend">{data.map((d, i) => <span key={d.name}><i style={{ background: PALETTE[i % PALETTE.length] }} />{d.name} <b>{Math.round(d.value / total * 100)}%</b></span>)}</div>
  </>
}

function RankedBars({ rows, total, onClick }: { rows: { type: string; count: number }[]; total: number; onClick?: () => void }) {
  const max = Math.max(...rows.map(r => r.count), 1)
  return <div className="nx-list">{rows.map((r, i) => <button key={r.type} className="nx-row" onClick={onClick} style={{ cursor: onClick ? 'pointer' : 'default' }}>
    <span style={{ width: 118, color: 'var(--text)', fontWeight: 550, textAlign: 'left' }}>{pretty(r.type)}</span>
    <span className="grow"><div className="nx-bar-track"><div className="nx-bar-fill" style={{ width: `${r.count / max * 100}%`, background: PALETTE[i % PALETTE.length] }} /></div></span>
    <span style={{ width: 64, textAlign: 'right', fontVariantNumeric: 'tabular-nums', color: 'var(--text)', fontWeight: 600 }}>{fmt(r.count)}</span>
    <span style={{ width: 44, textAlign: 'right', fontSize: 12, color: 'var(--text-3)' }}>{Math.round(r.count / total * 100)}%</span>
  </button>)}</div>
}

/* ============================================================
   OVERVIEW
   ============================================================ */
type WS = { id: string; name: string; industry: string }
const INK = '#1e1f22', LIME = '#d6f25b', LAV = '#b9b0f2'
const DOT_SHADES = ['#8d84e6', '#b9b0f2', '#d9d4f8', '#ececf3', '#1e1f22']

export function OverviewPage({ active, apiStatus, workspaces, onNavigate, onSelect }: { active: WS; apiStatus: string; workspaces: WS[]; onNavigate: (s: string) => void; onSelect: (w: any) => void }) {
  const d = useLiveData()
  const name = sessionStorage.getItem('nexus_display_name') || ''
  const hr = new Date().getHours(), greet = hr < 12 ? 'Good morning' : hr < 17 ? 'Good afternoon' : 'Good evening'
  const types: { type: string; count: number }[] = useMemo(() => [...(d.summary?.record_types || [])].sort((a: any, b: any) => b.count - a.count), [d.summary])
  const total = d.summary?.total_records || 0
  const mix = useMemo(() => statusMix(d.sample), [d.sample])
  const val = d.kpis?.financial_value_total ? inr(d.kpis.financial_value_total) : null
  const readyDocs = d.docs.filter(x => !/process|queue|pend|fail|error/i.test(x.status || '')).length
  const [b1, b2, b3] = types
  const s1 = 168, s2 = b1 && b2 ? Math.max(98, Math.round(s1 * Math.sqrt(b2.count / b1.count) * 1.05)) : 120, s3 = b1 && b3 ? Math.max(84, Math.round(s1 * Math.sqrt(b3.count / b1.count) * 1.05)) : 96
  const meters = types.slice(3, 6)
  const shade = (status: string) => { const i = mix.findIndex(m => m.key === status); return DOT_SHADES[Math.min(i < 0 ? 3 : i, 4)] }
  const dots = d.sample.length ? Array.from({ length: 56 }, (_, i) => shade(String(d.sample[Math.floor(i * d.sample.length / 56)].status || 'unknown'))) : []
  const lead = mix[0]

  return <>
    <div className="page-heading">
      <div><h1>Overview</h1><p>{greet}{name ? `, ${name}` : ''} · {active.name} · {active.industry} workspace</p></div>
      <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
        {val && <span className="nx-pill-lime">Recorded value &nbsp;₹{val.n} {val.u}</span>}
        <span className={`nx-chip ${apiStatus === 'online' ? 'live' : apiStatus === 'offline' ? 'bad' : ''}`}><i />{apiStatus === 'online' ? 'All services online' : apiStatus === 'offline' ? 'Backend offline' : 'Checking services'}</span>
        <button className="secondary-button" onClick={() => onNavigate('Documents')}><Upload size={15} />Upload document</button>
        <button className="primary-button" onClick={() => onNavigate('Data sources')}>Add data source</button>
      </div>
    </div>

    <div className="ov-grid">
      <section className="nx-card tall">
        <div className="nx-card-head"><span className="nx-ico"><Database size={17} /></span><h3 className="grow">Records by entity</h3><button className="text-button" onClick={() => onNavigate('Analytics')}>Analytics <ArrowRight size={13} /></button></div>
        {total ? <>
          <div className="ov-big">{fmt(total)}<small>records</small><span className="nx-tag">{types.length} types</span></div>
          <div className="ov-bubbles">
            {b1 && <div className="ov-bubble" style={{ left: 0, top: 6, width: s1, height: s1, background: LAV }}><div><b style={{ fontSize: 32 }}>{fmt(b1.count)}</b><span>{pretty(b1.type)}</span></div></div>}
            {b2 && <div className="ov-bubble" style={{ left: s1 - 20, top: 22, width: s2, height: s2, background: INK, color: '#fff' }}><div><b style={{ fontSize: Math.max(18, s2 / 4.6) }}>{fmt(b2.count)}</b><span>{pretty(b2.type)}</span></div></div>}
            {b3 && <div className="ov-bubble" style={{ left: Math.round(s1 * 0.6), top: Math.round(s1 * 0.68), width: s3, height: s3, background: LIME }}><div><b style={{ fontSize: Math.max(16, s3 / 4.4) }}>{fmt(b3.count)}</b><span>{pretty(b3.type)}</span></div></div>}
          </div>
          {meters.map((t, i) => <div className="ov-meter" key={t.type}><div className="r"><span className="n">{Math.max(1, Math.round(t.count / total * 100))}<small>%</small></span><span className="l">{pretty(t.type)} <i style={{ background: [LAV, INK, LIME][i] }} /></span></div><div className="bar"><i style={{ width: `${Math.max(4, t.count / total * 100 * 2.4)}%`, background: [LAV, INK, LIME][i] }} /></div></div>)}
        </> : <Empty title="No structured data yet">Import a dataset or seed the demo records to see the breakdown here.</Empty>}
      </section>

      <section className="nx-card ov-small">
        <div className="nx-card-head"><span className="nx-ico"><Files size={16} /></span><h3 className="grow">Documents</h3></div>
        <div className="row"><div className="ov-big">{fmt(d.docs.length)}<small>files</small></div><div className="kv">Ready<br /><b>{readyDocs} for search</b></div></div>
      </section>

      <section className="nx-card tall-2" style={{ gridRow: '1 / 3', gridColumn: 3 }}>
        <div className="nx-card-head"><span className="nx-ico"><BarChart3 size={16} /></span><h3 className="grow">Record status</h3></div>
        {lead ? <>
          <div className="ov-big">{Math.round(lead.value / d.sample.length * 100)}<small>% {lead.key}</small><span className="nx-tag">sampled</span></div>
          <div className="ov-dots">{dots.map((c, i) => <i key={i} style={{ background: c }} />)}</div>
          <div className="nx-legend">{mix.slice(0, 4).map((m, i) => <span key={m.key}><i style={{ background: DOT_SHADES[i] }} />{m.name}</span>)}</div>
        </> : <Empty title="Nothing to show yet" />}
      </section>

      <section className="nx-card ov-small">
        <div className="nx-card-head"><span className="nx-ico"><Link2 size={16} /></span><h3 className="grow">Relationships</h3></div>
        <div className="row"><div className="ov-big">{d.summary ? fmt(d.summary.total_relationships || 0) : '—'}</div><div className="kv">Per record<br /><b>{total ? (d.summary.total_relationships / total).toFixed(1) : '0'} links</b></div></div>
      </section>

      <section className="nx-card dark ov-activity">
        <div className="nx-card-head"><span className="nx-ico"><Activity size={16} /></span><h3 className="grow">Recent activity</h3><button className="text-button" style={{ color: '#fff' }} onClick={() => onNavigate('Activity')}>View all <ArrowRight size={13} /></button></div>
        {d.audit.length ? <div className="ov-act-grid">{d.audit.slice(0, 6).map((a: any) => <div className="ov-act" key={a.id}><i /><div><strong>{pretty(String(a.action).replace(/\./g, ' '))}</strong><small>{a.details?.filename || a.details?.email || pretty(a.resource_type || 'system')}</small></div><span className="time">{ago(a.created_at)}</span></div>)}</div> : <div className="nx-empty" style={{ color: '#8d8f96' }}><strong style={{ color: '#fff' }}>No activity recorded yet</strong>Sign-ins, uploads and imports will appear here.</div>}
      </section>
    </div>

    <div className="ov-ws">{workspaces.map(w => <button key={w.id} className={w.id === active.id ? 'on' : ''} onClick={() => w.id !== active.id && onSelect(w)}>
      <img className="nx-company" src={`/company-logos/${w.id}.svg`} alt="" onError={e => { (e.currentTarget as HTMLImageElement).style.visibility = 'hidden' }} />
      <span>{w.name}<small>{w.industry}</small></span></button>)}</div>
  </>
}

/* ============================================================
   ANALYTICS
   ============================================================ */
const TABS = ['Statistics', 'Business trends', 'Guided analysis', 'Reports'] as const
type Tab = typeof TABS[number]

export function AnalyticsPage({ active, onNavigate }: { active: WS; onNavigate: (s: string) => void }) {
  const [tab, setTab] = useState<Tab>('Statistics')
  const d = useLiveData()
  return <>
    <div className="page-heading">
      <div><h1>Analytics</h1><p>Statistics, trends and reports for {active.name}.</p></div>
      <span className="nx-chip live"><i />{tab === 'Business trends' ? 'Illustrative model' : 'Live workspace data'}</span>
    </div>
    <div className="module-tabs">{TABS.map(t => <button key={t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>{t}</button>)}</div>
    {d.loading ? <div className="nx-card"><Empty title="Loading workspace data…" /></div>
      : tab === 'Statistics' ? <Statistics d={d} active={active} onNavigate={onNavigate} />
      : tab === 'Business trends' ? <Trends active={active} />
      : tab === 'Guided analysis' ? <Guided d={d} />
      : <Reports d={d} active={active} />}
  </>
}

function Statistics({ d, active, onNavigate }: { d: Live; active: WS; onNavigate: (s: string) => void }) {
  const types: { type: string; count: number }[] = useMemo(() => [...(d.summary?.record_types || [])].sort((a: any, b: any) => b.count - a.count), [d.summary])
  const total = d.summary?.total_records || 0
  const mix = useMemo(() => statusMix(d.sample), [d.sample])
  const stacked = useMemo(() => {
    const keys = mix.slice(0, 5).map(m => m.key)
    const by: Record<string, any> = {}
    d.sample.forEach(r => { const t = pretty(r.record_type); by[t] ||= { name: t }; const k = keys.includes(r.status) ? pretty(r.status) : 'Other'; by[t][k] = (by[t][k] || 0) + 1 })
    return { rows: Object.values(by), series: [...keys.map(pretty), ...(d.sample.some(r => !keys.includes(r.status)) ? ['Other'] : [])] }
  }, [d.sample, mix])
  const avg = useMemo(() => {
    const acc: Record<string, { s: number; n: number }> = {}
    d.sample.forEach(r => { const a = amountOf(r.payload); if (a != null) { const t = pretty(r.record_type); acc[t] ||= { s: 0, n: 0 }; acc[t].s += a; acc[t].n++ } })
    return Object.entries(acc).map(([name, v]) => ({ name, value: Math.round(v.s / v.n) })).sort((a, b) => b.value - a.value)
  }, [d.sample])
  const val = d.kpis?.financial_value_total ? inr(d.kpis.financial_value_total) : null
  if (!total) return <div className="nx-card"><Empty title="No structured data in this workspace yet">Statistics are calculated from your records. Import a dataset in Data sources, or seed the demo dataset, and charts will appear here.<br /><button className="primary-button" style={{ marginTop: 14 }} onClick={() => onNavigate('Data sources')}>Go to Data sources</button></Empty></div>
  return <>
    <div className="nx-stats">
      <Stat tone="blue" icon={<Database size={16} />} label="Total records" value={fmt(total)} note="Across all entity types" />
      <Stat tone="violet" icon={<Layers3 size={16} />} label="Entity types" value={String(types.length)} note={types[0] ? `Largest: ${pretty(types[0].type)}` : ''} />
      <Stat tone="green" icon={<Link2 size={16} />} label="Relationships" value={fmt(d.summary.total_relationships || 0)} note={`${(d.summary.total_relationships / Math.max(total, 1)).toFixed(1)} links per record`} />
      <Stat tone="amber" icon={<Wallet size={16} />} label="Recorded value" value={val ? `₹${val.n}` : '—'} unit={val?.u} note="Sum of amount fields" />
    </div>
    <div className="nx-grid-2">
      <section className="nx-card"><div className="nx-card-head"><div><h3>Status by entity</h3><p className="sub">Sample of up to 60 records per entity type</p></div></div>
        <div style={{ height: 280 }}><ResponsiveContainer width="100%" height="100%"><BarChart data={stacked.rows} margin={{ left: -12, right: 4, top: 6 }}>
          <CartesianGrid vertical={false} /><XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={12} interval={0} /><YAxis tickLine={false} axisLine={false} fontSize={12} />
          <Tooltip content={<Tip />} cursor={{ fill: 'var(--hi)' }} /><Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12, color: 'var(--text-2)' }} />
          {stacked.series.map((s, i) => <Bar key={s} dataKey={s} stackId="a" fill={PALETTE[i % PALETTE.length]} radius={i === stacked.series.length - 1 ? [4, 4, 0, 0] : 0} />)}
        </BarChart></ResponsiveContainer></div></section>
      <section className="nx-card"><div className="nx-card-head"><div><h3>Status mix</h3><p className="sub">All sampled records</p></div></div><Donut data={mix.slice(0, 6)} /></section>
    </div>
    <div className="nx-grid-2">
      <section className="nx-card"><div className="nx-card-head"><div><h3>Records by entity</h3><p className="sub">Exact counts from the workspace</p></div></div><RankedBars rows={types} total={total} /></section>
      <section className="nx-card"><div className="nx-card-head"><div><h3>Average value</h3><p className="sub">Mean amount per entity (sample) · ₹</p></div></div>
        {avg.length ? <div style={{ height: 260 }}><ResponsiveContainer width="100%" height="100%"><BarChart data={avg} layout="vertical" margin={{ left: 20, right: 12 }}>
          <CartesianGrid horizontal={false} /><XAxis type="number" tickLine={false} axisLine={false} fontSize={12} tickFormatter={v => v >= 1e5 ? `${(v / 1e5).toFixed(0)}L` : v >= 1e3 ? `${(v / 1e3).toFixed(0)}k` : v} />
          <YAxis type="category" dataKey="name" tickLine={false} axisLine={false} fontSize={12} width={90} /><Tooltip content={<Tip suffix=" ₹" />} cursor={{ fill: 'var(--hi)' }} />
          <Bar dataKey="value" radius={[0, 5, 5, 0]} barSize={16}>{avg.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}</Bar></BarChart></ResponsiveContainer></div> : <Empty title="No monetary fields in this sample" />}
      </section>
    </div>
    <p className="sub" style={{ color: 'var(--text-3)', fontSize: 12.5 }}>{active.name} dataset is synthetic. Status and value charts use a stratified sample; totals are exact.</p>
  </>
}

/* ---- illustrative business trends (deterministic, clearly labelled) ---- */
const FOCUS: Record<string, { unit: string; label: string; cats: string[]; base: number }> = {
  nexusbank: { unit: '₹ Cr', label: 'Net deposits', cats: ['Deposits', 'Loans', 'Cards', 'Treasury'], base: 62 },
  technova: { unit: '₹ Cr', label: 'Billable revenue', cats: ['Cloud', 'Consulting', 'Managed services', 'Licences'], base: 14 },
  swiftmove: { unit: '₹ Cr', label: 'Freight revenue', cats: ['Express', 'Surface', 'Cold chain', 'Last mile'], base: 5 },
  shopsphere: { unit: '₹ Cr', label: 'Gross merchandise value', cats: ['Electronics', 'Fashion', 'Home', 'Grocery'], base: 24 },
  medicore: { unit: '₹ Cr', label: 'Billing collected', cats: ['Outpatient', 'Diagnostics', 'Inpatient', 'Pharmacy'], base: 3.4 },
}
function rng(seed: number) { return () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296 } }
function Trends({ active }: { active: WS }) {
  const f = FOCUS[active.id] || FOCUS.nexusbank
  const m = useMemo(() => {
    const r = rng([...active.id].reduce((a, c) => a + c.charCodeAt(0), 7)); const mo = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    const rows = mo.map((name, i) => { const season = 1 + Math.sin((i / 12) * Math.PI * 2 - 1) * 0.07; const cur = f.base * (0.82 + i * 0.022) * season * (0.97 + r() * 0.06); return { name, current: +cur.toFixed(1), previous: +(cur * (0.86 + r() * 0.05)).toFixed(1), service: +(93 + Math.sin(i / 2) * 2 + r() * 2).toFixed(1) } })
    const w = f.cats.map(() => 0.15 + r()); const sum = w.reduce((a, b) => a + b, 0)
    return { rows, mix: f.cats.map((name, i) => ({ name, value: Math.round(w[i] / sum * 100) })) }
  }, [active.id, f])
  const last = m.rows[11], prev = m.rows[10], ytd = m.rows.reduce((a, b) => a + b.current, 0), ytdPrev = m.rows.reduce((a, b) => a + b.previous, 0)
  return <>
    <div className="demo-banner" style={{ marginBottom: 16 }}><strong>Illustrative model data</strong><span>These trends are generated to show how this dashboard reads for a {active.industry.toLowerCase()} business. They are not calculated from your records — see the Statistics tab for live figures.</span></div>
    <div className="nx-stats">
      <Stat tone="blue" icon={<BarChart3 size={16} />} label={f.label} value={last.current.toFixed(1)} unit={f.unit} note="Latest month" />
      <Stat tone="violet" icon={<ArrowUpRight size={16} />} label="Month on month" value={`${((last.current / prev.current - 1) * 100).toFixed(1)}%`} note="vs previous month" />
      <Stat tone="green" icon={<Building2 size={16} />} label="Year to date" value={ytd.toFixed(0)} unit={f.unit} note={`${((ytd / ytdPrev - 1) * 100).toFixed(1)}% vs last year`} />
      <Stat tone="amber" icon={<ShieldCheck size={16} />} label="Service level" value={`${last.service}%`} note="Target 95%" />
    </div>
    <div className="nx-grid-2">
      <section className="nx-card"><div className="nx-card-head"><div><h3>{f.label}</h3><p className="sub">Monthly, this year vs last year · {f.unit}</p></div></div>
        <div style={{ height: 290 }}><ResponsiveContainer width="100%" height="100%"><AreaChart data={m.rows} margin={{ left: -14, right: 6, top: 8 }}>
          <defs><linearGradient id="gc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#8d84e6" stopOpacity={.4} /><stop offset="1" stopColor="#8d84e6" stopOpacity={0} /></linearGradient></defs>
          <CartesianGrid vertical={false} /><XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={12} /><YAxis tickLine={false} axisLine={false} fontSize={12} />
          <Tooltip content={<Tip />} />
          <Area type="monotone" dataKey="previous" name="Last year" stroke="#9aa0aa" strokeDasharray="4 4" strokeWidth={1.5} fill="none" />
          <Area type="monotone" dataKey="current" name="This year" stroke="#8d84e6" strokeWidth={2.4} fill="url(#gc)" />
        </AreaChart></ResponsiveContainer></div></section>
      <section className="nx-card"><div className="nx-card-head"><div><h3>Mix by line of business</h3><p className="sub">Share of {f.label.toLowerCase()}</p></div></div><Donut data={m.mix} /></section>
    </div>
    <section className="nx-card"><div className="nx-card-head"><div><h3>Service level</h3><p className="sub">Monthly % against a 95% target</p></div></div>
      <div style={{ height: 210 }}><ResponsiveContainer width="100%" height="100%"><LineChart data={m.rows} margin={{ left: -14, right: 6, top: 8 }}>
        <CartesianGrid vertical={false} /><XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={12} /><YAxis domain={[88, 100]} tickLine={false} axisLine={false} fontSize={12} />
        <Tooltip content={<Tip suffix="%" />} /><ReferenceLine y={95} stroke="#9bbd1f" strokeDasharray="5 5" />
        <Line type="monotone" dataKey="service" name="Service level" stroke="#1e1f22" strokeWidth={2.4} dot={{ r: 3, fill: '#1e1f22', strokeWidth: 0 }} /></LineChart></ResponsiveContainer></div></section>
  </>
}

/* ---- guided analysis: answers computed from real data ---- */
function Guided({ d }: { d: Live }) {
  const [q, setQ] = useState<string | null>(null)
  const types: { type: string; count: number }[] = [...(d.summary?.record_types || [])].sort((a: any, b: any) => b.count - a.count)
  const mix = statusMix(d.sample)
  const attention = mix.filter(m => /pend|review|flag|open|fail|overdue/i.test(m.key))
  const questions: Record<string, () => React.ReactNode> = {
    'Which entity has the most records?': () => types.length ? <><p><b>{pretty(types[0].type)}</b> is the largest entity with <b>{fmt(types[0].count)}</b> records ({Math.round(types[0].count / d.summary.total_records * 100)}% of the workspace).</p><RankedBars rows={types.slice(0, 5)} total={d.summary.total_records} /></> : <p>No structured records are loaded for this workspace.</p>,
    'What is the total recorded value?': () => d.kpis?.financial_value_total ? <p>Amount fields across all records add up to <b>₹{inr(d.kpis.financial_value_total).n} {inr(d.kpis.financial_value_total).u}</b> ({fmt(Math.round(d.kpis.financial_value_total))} INR). The dataset is synthetic.</p> : <p>No monetary fields were found.</p>,
    'How are records distributed by status?': () => mix.length ? <><p>Based on a sample of {fmt(d.sample.length)} records:</p><Donut data={mix.slice(0, 6)} /></> : <p>No records to analyse.</p>,
    'Which records need attention?': () => mix.length ? (attention.length ? <p>In the sample, {attention.map(a => `${fmt(a.value)} are ${a.key}`).join(', ')}. Open <b>Data intelligence</b> and search by status to inspect them.</p> : <p>Nothing in the sample is flagged, pending or under review.</p>) : <p>No records to analyse.</p>,
  }
  return <section className="nx-card">
    <div className="nx-card-head"><div><h3>Ask a question</h3><p className="sub">Answers are calculated from your workspace records, not generated text.</p></div></div>
    <div className="nx-chips" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 16 }}>{Object.keys(questions).map(k => <button key={k} className="secondary-button" style={q === k ? { borderColor: 'var(--accent)', color: 'var(--accent)' } : {}} onClick={() => setQ(k)}>{k}</button>)}</div>
    {q ? <div className="nx-card" style={{ background: 'var(--hi)', boxShadow: 'none' }}><h3 style={{ marginBottom: 8 }}>{q}</h3><div style={{ color: 'var(--text-2)', fontSize: 14, lineHeight: 1.6 }}>{questions[q]()}</div></div> : <Empty title="Pick a question to begin" />}
  </section>
}

/* ---- reports: real CSV exports ---- */
function Reports({ d, active }: { d: Live; active: WS }) {
  const slug = active.id
  const items: [string, string, number, () => void][] = [
    ['Records by entity', 'Exact record counts per entity type', d.summary?.record_types?.length || 0, () => download(`${slug}-records-by-entity.csv`, [['Entity', 'Records'], ...(d.summary?.record_types || []).map((t: any) => [t.type, t.count])])],
    ['Status summary', 'Status counts from the sampled records', statusMix(d.sample).length, () => download(`${slug}-status-summary.csv`, [['Status', 'Records (sample)'], ...statusMix(d.sample).map(s => [s.key, s.value])])],
    ['Document inventory', 'Uploaded documents and their processing state', d.docs.length, () => download(`${slug}-documents.csv`, [['File', 'Status', 'Size (bytes)', 'Uploaded'], ...d.docs.map((x: any) => [x.filename || x.name, x.status, x.size_bytes ?? x.size, x.created_at])])],
    ['Recent audit events', 'Latest recorded workspace actions', d.audit.length, () => download(`${slug}-audit.csv`, [['Action', 'Resource', 'Detail', 'Time'], ...d.audit.map((a: any) => [a.action, a.resource_type, a.details?.email || a.details?.filename || '', a.created_at])])],
  ]
  return <section className="nx-card"><div className="nx-card-head"><div><h3>Exports</h3><p className="sub">CSV files generated in your browser from live data</p></div></div>
    <div className="nx-list">{items.map(([t, s, n, fn]) => <div className="nx-row" key={t}><span className="nx-ico"><FileText size={16} /></span>
      <span className="grow"><strong>{t}</strong><small>{s} · {n} {n === 1 ? 'row' : 'rows'}</small></span>
      <button className="secondary-button" disabled={!n} onClick={fn} style={!n ? { opacity: .5 } : {}}><Download size={14} />CSV</button></div>)}</div></section>
}
