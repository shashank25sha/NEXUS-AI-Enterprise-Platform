import { useState } from 'react'
import { ArrowRight, Eye, EyeOff } from 'lucide-react'
import { BrandLogo, CREDIT, NexusMark } from './Brand'

const WORKSPACES = [
  ['nexusbank', 'NexusBank', 'Banking'], ['technova-solutions', 'TechNova Solutions', 'Technology'],
  ['swiftmove-logistics', 'SwiftMove Logistics', 'Logistics'], ['shopsphere', 'ShopSphere', 'E-commerce'],
  ['medicore-healthcare', 'MediCore Healthcare', 'Healthcare'],
]
const KEYS: Record<string, string> = { nexusbank: 'NexusBank', 'technova-solutions': 'TechNova Solutions', 'swiftmove-logistics': 'SwiftMove Logistics', shopsphere: 'ShopSphere', medicore: 'MediCore Healthcare' }
const SHORT: Record<string, string> = { NexusBank: 'nexusbank', 'TechNova Solutions': 'technova', 'SwiftMove Logistics': 'swiftmove', ShopSphere: 'shopsphere', 'MediCore Healthcare': 'medicore' }

export default function Login({ onSuccess }: { onSuccess: () => void }) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  // The name is asked every time: nothing is remembered or pre-filled.
  const [displayName, setDisplayName] = useState('')
  const [email, setEmail] = useState(''), [password, setPassword] = useState(''), [orgName, setOrgName] = useState('')
  const [org, setOrg] = useState('nexusbank')
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [showPw, setShowPw] = useState(false)

  const readApi = async (r: Response) => {
    const d = await r.json().catch(() => null)
    if (!d || typeof d !== 'object') throw new Error(`The server returned an empty or invalid response (HTTP ${r.status}). Please check that the backend is running.`)
    if (!r.ok) throw new Error(d.detail || `Request failed (HTTP ${r.status})`)
    return d
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); if (busy) return
    setBusy(true); setError('')
    try {
      const endpoint = mode === 'register' ? '/api/v1/auth/register' : '/api/v1/auth/login'
      const body = mode === 'register' ? { organization_name: orgName, full_name: displayName.trim(), email, password, industry: 'General' } : { email, password }
      const { access_token: token } = await readApi(await fetch(endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }))
      sessionStorage.setItem('nexus_token', token)
      const auth = { headers: { Authorization: `Bearer ${token}` } }
      const [u, o] = await Promise.all([fetch('/api/v1/auth/me', auth).then(readApi), fetch('/api/v1/organizations', auth).then(readApi)])
      if (!Array.isArray(o) || !o.length) throw new Error('Sign-in worked, but no organization is assigned to this account. Check the demo seed and memberships.')
      const map: Record<string, string> = {}
      for (const x of o) { const key = KEYS[x.slug] || x.name; map[SHORT[key] || x.slug] = x.id }
      sessionStorage.setItem('nexus_org_map', JSON.stringify(map))
      const chosen = o.find((x: any) => x.slug === org) || o[0]
      sessionStorage.setItem('nexus_org', chosen.id)
      sessionStorage.setItem('nexus_user_name', u.full_name || '')
      sessionStorage.setItem('nexus_email', u.email || email)
      sessionStorage.setItem('nexus_display_name', displayName.trim())
      onSuccess()
    } catch (err: any) { setError(err.message || 'Unable to sign in. Check the backend logs.') }
    finally { setBusy(false) }
  }

  return <div className="nx-login">
    <section className="nx-login-brand">
      <i className="c1" /><i className="c2" />
      <div className="nx-login-lockup">
        <NexusMark tone="ink" className="nx-login-mark" />
        <BrandLogo variant="wordmark" tone="light" className="nx-login-word" />
        <p>BUSINESS WORKSPACE</p>
      </div>
      <span className="nx-login-credit">{CREDIT}</span>
    </section>

    <section className="nx-login-side">
      <form className="nx-login-box" onSubmit={submit}>
        <div className="nx-login-mobile-brand"><NexusMark tone="ink" className="nx-login-mark-sm" /><BrandLogo variant="wordmark" tone="light" className="nx-login-word-sm" /></div>
        <h1>{mode === 'login' ? 'Welcome back' : 'Create your account'}</h1>
        <p className="lead">{mode === 'login' ? 'Sign in to open your workspace.' : 'Set up an organization to get started.'}</p>

        <label className="nx-f"><span>Your name</span>
          <input required minLength={2} maxLength={60} value={displayName} onChange={e => setDisplayName(e.target.value)} placeholder="What should we call you?" autoComplete="off" autoFocus />
          <small>We'll use it to greet you.</small>
        </label>
        {mode === 'register' && <label className="nx-f"><span>Organization</span><input required minLength={2} value={orgName} onChange={e => setOrgName(e.target.value)} placeholder="Company name" autoComplete="organization" /></label>}
        <label className="nx-f"><span>Email</span><input type="email" required value={email} onChange={e => setEmail(e.target.value)} placeholder="you@company.com" autoComplete="email" /></label>
        <label className="nx-f"><span>Password</span>
          <div className="nx-pw"><input type={showPw ? 'text' : 'password'} required minLength={10} value={password} onChange={e => setPassword(e.target.value)} placeholder="At least 10 characters" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
            <button type="button" onClick={() => setShowPw(v => !v)} aria-label={showPw ? 'Hide password' : 'Show password'}>{showPw ? <EyeOff size={17} /> : <Eye size={17} />}</button></div>
        </label>
        {mode === 'login' && <label className="nx-f"><span>Workspace</span>
          <select value={org} onChange={e => setOrg(e.target.value)}>{WORKSPACES.map(([id, n, ind]) => <option key={id} value={id}>{n} · {ind}</option>)}</select></label>}

        {error && <div className="nx-login-error" role="alert">{error}</div>}
        <button className="nx-submit" disabled={busy}><span>{busy ? 'Signing in…' : mode === 'login' ? 'Sign in' : 'Create account'}</span><i>{busy ? <b className="nx-spinner" /> : <ArrowRight size={18} />}</i></button>
        <div className="nx-login-alt">
          <button type="button" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>{mode === 'login' ? 'Create an account' : 'Back to sign in'}</button>
          {mode === 'login' && <button type="button" onClick={() => { setEmail('demo@nexus.ai'); setPassword('NexusDemo@2026') }}>Use demo credentials</button>}
        </div>
      </form>
    </section>
  </div>
}
