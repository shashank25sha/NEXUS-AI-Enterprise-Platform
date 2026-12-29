import { ArrowRight } from 'lucide-react'
import AiCore from './AiCore'
import { Action, Msg, ask, run } from './copilot'

export function act(a: Action) { if (a.command) run(a.command); else ask(a.label) }

export function MessageView({ m }: { m: Msg }) {
  const mine = m.role === 'user'
  return <div className={`nx-msg ${m.role}`}>
    <p>{m.content}</p>
    {!!m.steps?.length && <ol className="nx-steps">{m.steps.map((s, i) => <li key={i}>{s}</li>)}</ol>}
    {!!m.facts?.length && <dl className="nx-facts">{m.facts.map(([k, v], i) => <div key={i}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>}
    {!mine && !!m.actions?.length && <div className="nx-chips">{m.actions.map((a, i) => <button key={i} onClick={() => act(a)}>{a.label}<ArrowRight size={12} /></button>)}</div>}
    {!mine && m.source === 'workspace' && <span className="nx-src">From your workspace data</span>}
  </div>
}

export function Thinking({ phase }: { phase: string }) {
  return <div className="nx-msg assistant nx-think"><AiCore state="thinking" className="mini" /><span>{phase || 'Thinking'}<i className="d">.</i><i className="d">.</i><i className="d">.</i></span></div>
}
