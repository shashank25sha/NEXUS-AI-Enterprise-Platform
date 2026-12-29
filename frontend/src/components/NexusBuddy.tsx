import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { Maximize2, Minus, Send, X } from 'lucide-react'
import { NexusMark } from './Brand'
import AiCore from './AiCore'
import { MessageView, Thinking } from './CopilotUI'
import { SUGGESTIONS, ask, run, useCopilot } from './copilot'
import type { BoyPose } from './Boy3D'

const Boy3D = lazy(() => import('./Boy3D'))
const MIN_KEY = 'nexus_buddy_min'

export default function NexusBuddy({ section, workspaceName }: { section: string; workspaceName: string }) {
  const name = sessionStorage.getItem('nexus_display_name') || 'there'
  const { msgs, busy, phase } = useCopilot()
  const [open, setOpen] = useState(false)
  const [minimised, setMinimised] = useState(() => localStorage.getItem(MIN_KEY) === '1')
  const [input, setInput] = useState('')
  const [bubble, setBubble] = useState(true)
  const [flash, setFlash] = useState<BoyPose | null>('wave')
  const scroller = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const seen = useRef(msgs.length)

  useEffect(() => { const a = setTimeout(() => setFlash(null), 2800), b = setTimeout(() => setBubble(false), 8000); return () => { clearTimeout(a); clearTimeout(b) } }, [])
  useEffect(() => { scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: 'smooth' }) }, [msgs, busy, open])
  useEffect(() => { if (open) { setBubble(false); window.setTimeout(() => inputRef.current?.focus(), 250) } }, [open])
  useEffect(() => { const k = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false) }; window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k) }, [])
  useEffect(() => { const h = () => { setMinimised(false); setOpen(true) }; window.addEventListener('nexus:open-buddy', h); return () => window.removeEventListener('nexus:open-buddy', h) }, [])
  useEffect(() => { if (msgs.length > seen.current && !busy) { setFlash('wave'); const t = setTimeout(() => setFlash(null), 1400); seen.current = msgs.length; return () => clearTimeout(t) } seen.current = msgs.length }, [msgs.length, busy])

  const send = (t?: string) => { const v = (t ?? input).trim(); if (!v) return; setInput(''); ask(v) }
  const pose: BoyPose = flash ?? (busy ? 'think' : 'idle')
  const look = open ? { x: -0.75, y: input ? 0.35 : 0.05 } : null
  const chips = (SUGGESTIONS[section] || SUGGESTIONS._).slice(0, 3)

  if (minimised) return <button className="nx-buddy-min" onClick={() => { setMinimised(false); localStorage.removeItem(MIN_KEY) }} aria-label="Show Nex, the assistant" title="Show Nex"><span className="nx-logo"><NexusMark /></span></button>

  return <div className={`nx-buddy ${open ? 'open' : ''}`}>
    {open && <section className="nx-chat" role="dialog" aria-label="NEXUS copilot">
      <header>
        <AiCore className="head" state={busy ? 'thinking' : 'idle'} />
        <div className="grow"><strong>Nex</strong><span>{busy ? phase || 'Thinking…' : `Copilot · ${workspaceName}`}</span></div>
        <div className="nx-chat-tools">
          <button onClick={() => { setOpen(false); run({ section: 'AI assistant' }) }} aria-label="Open full screen" title="Open full screen"><Maximize2 size={14} /></button>
          <button onClick={() => { setMinimised(true); setOpen(false); localStorage.setItem(MIN_KEY, '1') }} aria-label="Hide assistant" title="Hide Nex"><Minus size={15} /></button>
          <button onClick={() => setOpen(false)} aria-label="Close chat"><X size={15} /></button>
        </div>
      </header>
      <div className="nx-chat-body" ref={scroller}>
        {!msgs.length && <div className="nx-chat-hello">
          <p>Hi {name}! I'm Nex. I can open any section, explain this page, guide you through tasks and read figures from {workspaceName}.</p>
          <div className="nx-chips">{['Explain this page', ...chips].map(s => <button key={s} onClick={() => send(s)}>{s}</button>)}</div>
        </div>}
        {msgs.map(m => <MessageView key={m.id} m={m} />)}
        {busy && <Thinking phase={phase} />}
      </div>
      <form className="nx-chat-input" onSubmit={e => { e.preventDefault(); send() }}>
        <textarea ref={inputRef} rows={1} value={input} placeholder="Ask Nex…" onChange={e => setInput(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }} />
        <button disabled={busy || !input.trim()} aria-label="Send"><Send size={16} /></button>
      </form>
    </section>}

    {bubble && !open && <div className="nx-bubble" onClick={() => setOpen(true)}>Hi {name}! Need a hand with {workspaceName}?</div>}
    <button className="nx-buddy-stage" onClick={() => setOpen(v => !v)} aria-label={open ? 'Close assistant' : 'Open the NEXUS copilot'} aria-expanded={open}>
      <Suspense fallback={null}><Boy3D className="nx-buddy-canvas" pose={pose} look={look} framing="bust" /></Suspense>
      {!open && <span className="nx-buddy-label">Ask Nex</span>}
    </button>
  </div>
}
