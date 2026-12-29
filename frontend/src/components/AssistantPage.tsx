import { useEffect, useRef, useState } from 'react'
import { ArrowUp, RotateCcw } from 'lucide-react'
import AiCore from './AiCore'
import { MessageView, Thinking } from './CopilotUI'
import { ask, resetCopilot, useCopilot } from './copilot'

type WS = { id: string; name: string; industry: string }
const PILLS = [
  'Summarise this workspace', 'Open analytics', 'How do I upload a document?',
  'Explain this page', 'Show recent activity', 'Which entity has the most records?',
]

export default function AssistantPage({ active }: { active: WS; section: string }) {
  const { msgs, busy, phase } = useCopilot()
  const [input, setInput] = useState('')
  const end = useRef<HTMLDivElement>(null)
  const name = sessionStorage.getItem('nexus_display_name') || ''
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [msgs, busy])
  const send = (t?: string) => { const v = (t ?? input).trim(); if (!v) return; setInput(''); ask(v) }
  const empty = !msgs.length

  return <div className={`ai-page ${empty ? 'empty' : 'thread'}`}>
    {empty ? <div className="ai-hero">
      <AiCore className="hero" state={busy ? 'thinking' : 'idle'} />
      <h1>Hello, I'm <span>Nex</span></h1>
      <p>{name ? `Your NEXUS copilot, ${name}. ` : 'Your NEXUS copilot. '}How can I help you today?</p>
      <div className="ai-pills">{PILLS.map(p => <button key={p} onClick={() => send(p)}>{p}</button>)}</div>
    </div> : <>
      <div className="ai-bar">
        <AiCore className="head" state={busy ? 'thinking' : 'idle'} />
        <div className="grow"><strong>Nex</strong><small>{busy ? phase || 'Thinking' : `Copilot · ${active.name}`}</small></div>
        <button className="secondary-button" onClick={resetCopilot}><RotateCcw size={14} />New conversation</button>
      </div>
      <div className="ai-scroll">
        {msgs.map(m => <MessageView key={m.id} m={m} />)}
        {busy && <Thinking phase={phase} />}
        <div ref={end} />
      </div>
    </>}
    <form className="ai-compose" onSubmit={e => { e.preventDefault(); send() }}>
      <textarea rows={1} value={input} placeholder="Ask anything…" onChange={e => setInput(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }} />
      <button disabled={busy || !input.trim()} aria-label="Send"><ArrowUp size={19} /></button>
    </form>
  </div>
}
