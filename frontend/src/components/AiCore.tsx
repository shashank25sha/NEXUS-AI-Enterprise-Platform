import { CSSProperties } from 'react'

export type CoreState = 'idle' | 'thinking' | 'listening'
const BARS = [10, 18, 30, 46, 64, 86, 64, 46, 30, 18, 10]

/** The assistant's round animation: a dark sphere with a live sound-wave, ringed by slow orbiting arcs. Faster and brighter while thinking. */
export default function AiCore({ state = 'idle', className = '' }: { state?: CoreState; className?: string }) {
  const k = state === 'thinking' ? 2.6 : 1
  const spin = (base: number, rev = false) => <animateTransform attributeName="transform" type="rotate" from={rev ? '360 170 170' : '0 170 170'} to={rev ? '0 170 170' : '360 170 170'} dur={`${(base / k).toFixed(2)}s`} repeatCount="indefinite" />
  return <div className={`nx-orb ${state} ${className}`} role="img" aria-label={state === 'thinking' ? 'NEXUS assistant is thinking' : 'NEXUS assistant'}>
    <svg className="rings" viewBox="0 0 340 340" aria-hidden="true">
      <circle className="dash" cx="170" cy="170" r="160" />
      <circle className="thin" cx="170" cy="170" r="140" />
      <g><path className="arc a" d="M170 30 A140 140 0 0 1 300 118" /><circle className="dot a" cx="300" cy="118" r="5.5" />{spin(16)}</g>
      <g><path className="arc b" d="M40 230 A140 140 0 0 0 130 306" /><circle className="dot b" cx="130" cy="306" r="4.5" />{spin(11, true)}</g>
    </svg>
    <div className="sphere"><div className="wave">{BARS.map((h, i) => <i key={i} style={{ '--h': `${h}px`, '--d': `${(i * 0.09).toFixed(2)}s` } as CSSProperties} />)}</div></div>
  </div>
}
