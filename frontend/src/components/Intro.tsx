import { useEffect, useRef, useState } from 'react'
import { Play, Volume2, VolumeX } from 'lucide-react'
import { CREDIT, NexusMark, TRIANGLE } from './Brand'
import { IntroAudio, startIntroSound } from './sound'

const LIME: [number, number, number] = [214, 242, 91]
const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v))
const easeOut = (t: number) => 1 - Math.pow(1 - clamp(t), 3)

/** Canvas: light flare, then a lime wireframe cube that builds, rotates and bursts into sparks. */
function CubeCanvas() {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const c = ref.current!; const g = c.getContext('2d')!
    let raf = 0, W = 0, H = 0
    const dpr = 0.7 // glows are soft, so a lower-resolution canvas looks the same and stays smooth on slower machines
    const resize = () => { W = c.clientWidth; H = c.clientHeight; c.width = W * dpr; c.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0) }
    resize(); window.addEventListener('resize', resize)
    const col = (a: number) => `rgba(${LIME[0]},${LIME[1]},${LIME[2]},${a})`
    const sparks = Array.from({ length: 70 }, () => { const a = Math.random() * 6.283, v = 60 + Math.random() * 260; return { a, v, r: 0.8 + Math.random() * 1.8 } })
    const V: [number, number, number][] = []
    for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) V.push([x, y, z])
    const E: [number, number][] = []
    for (let i = 0; i < 8; i++) for (let j = i + 1; j < 8; j++) { const d = V[i].filter((v, k) => v !== V[j][k]).length; if (d === 1) E.push([i, j]) }
    const start = performance.now()
    const draw = () => {
      const t = (performance.now() - start) / 1000
      g.clearRect(0, 0, W, H)
      const cx = W / 2, cy = H / 2, m = Math.min(W, H)
      // ambient glow
      const amb = g.createRadialGradient(cx, cy, 0, cx, cy, m * 0.7); amb.addColorStop(0, col(0.07 + 0.05 * Math.sin(t))); amb.addColorStop(1, col(0)); g.fillStyle = amb; g.fillRect(cx - m * 0.7, cy - m * 0.7, m * 1.4, m * 1.4)
      // 1. flare: three rays from a point
      const fa = clamp(t / 1.2) * (1 - clamp((t - 1.5) / 0.9))
      if (fa > 0) {
        const L = easeOut(t / 1.2) * m * 0.3, oy = cy + m * 0.05
        for (const ang of [-90, 30, 150]) {
          const r = ang * Math.PI / 180, x2 = cx + Math.cos(r) * L, y2 = oy + Math.sin(r) * L
          const lg = g.createLinearGradient(cx, oy, x2, y2); lg.addColorStop(0, `rgba(255,255,255,${fa})`); lg.addColorStop(0.35, col(fa * 0.8)); lg.addColorStop(1, col(0))
          g.strokeStyle = lg; g.lineWidth = 2.2; g.shadowColor = col(1); g.shadowBlur = 26; g.beginPath(); g.moveTo(cx, oy); g.lineTo(x2, y2); g.stroke()
        }
        g.shadowBlur = 0
        const gl = g.createRadialGradient(cx, oy, 0, cx, oy, 90 * fa + 10); gl.addColorStop(0, `rgba(255,255,255,${fa * 0.8})`); gl.addColorStop(1, col(0)); g.fillStyle = gl; g.fillRect(cx - 120, oy - 120, 240, 240)
      }
      // 2. cube
      const cubeA = clamp((t - 1.0) / 0.6) * (1 - clamp((t - 4.0) / 0.55))
      if (cubeA > 0) {
        const p = clamp((t - 1.2) / 2.4), zoom = 0.55 + 0.45 * easeOut((t - 1) / 1.4) + clamp((t - 4.0) / 0.55) * 0.9
        const S = m * 0.17 * zoom, ay = 0.6 + t * 0.55, ax = 0.55 + Math.sin(t * 0.7) * 0.15
        const rot = ([x, y, z]: number[]) => { const c1 = Math.cos(ay), s1 = Math.sin(ay), x1 = x * c1 + z * s1, z1 = -x * s1 + z * c1; const c2 = Math.cos(ax), s2 = Math.sin(ax); return [x1, y * c2 - z1 * s2, y * s2 + z1 * c2] }
        const pr = (v: number[]) => { const [x, y, z] = rot(v), f = 4 / (4 + z); return [cx + x * S * f, cy + y * S * f] }
        const seg = (a: number[], b: number[], frac: number) => { if (frac <= 0) return; const A = pr(a), B = pr(b); g.beginPath(); g.moveTo(A[0], A[1]); g.lineTo(A[0] + (B[0] - A[0]) * frac, A[1] + (B[1] - A[1]) * frac); g.stroke() }
        g.lineCap = 'round'
        // grid lines on all six faces
        g.strokeStyle = col(0.5 * cubeA); g.lineWidth = 1; g.shadowColor = col(0.8); g.shadowBlur = 8
        const N = 6
        for (let axis = 0; axis < 3; axis++) for (const s of [-1, 1]) for (let i = 1; i < N; i++) {
          const u = -1 + (2 * i) / N, k = (axis + 1) % 3, l = (axis + 2) % 3
          const mk = (a: number, b: number) => { const v = [0, 0, 0]; v[axis] = s; v[k] = a; v[l] = b; return v }
          const fr = clamp((p - 0.2 - i * 0.02) / 0.55)
          seg(mk(u, -1), mk(u, 1), fr); seg(mk(-1, u), mk(1, u), fr)
        }
        g.strokeStyle = col(cubeA); g.lineWidth = 2.4; g.shadowBlur = 20
        for (const [i, j] of E) seg(V[i], V[j], clamp(p * 1.7))
        g.shadowBlur = 0
      }
      // 3. flash and sparks
      const fl = clamp(1 - Math.abs(t - 4.25) / 0.35)
      if (fl > 0) { const gf = g.createRadialGradient(cx, cy, 0, cx, cy, m * 0.6); gf.addColorStop(0, `rgba(255,255,255,${fl * 0.85})`); gf.addColorStop(0.4, col(fl * 0.35)); gf.addColorStop(1, col(0)); g.fillStyle = gf; g.fillRect(0, 0, W, H) }
      if (t > 4.15 && t < 5.6) { const q = (t - 4.15) / 1.45; for (const s of sparks) { const d = s.v * easeOut(q) * 1.3; g.fillStyle = col(0.9 * (1 - q)); g.beginPath(); g.arc(cx + Math.cos(s.a) * d, cy + Math.sin(s.a) * d * 0.8, s.r * (1 - q * 0.5), 0, 6.283); g.fill() } }
      raf = requestAnimationFrame(draw)
    }
    draw()
    return () => { cancelAnimationFrame(raf); window.removeEventListener('resize', resize) }
  }, [])
  return <canvas ref={ref} className="nx-intro-canvas" aria-hidden="true" />
}

export default function Intro({ onDone }: { onDone: () => void }) {
  const [phase, setPhase] = useState<'gate' | 'play' | 'leave'>('gate')
  const [muted, setMuted] = useState(false)
  const audio = useRef<IntroAudio | null>(null)
  const cb = useRef(onDone); cb.current = onDone
  const reduce = useRef(window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  const completed = useRef(false)
  const finish = () => { if (completed.current) return; completed.current = true; audio.current?.stop(); cb.current() }

  const begin = (sound: boolean) => { if (sound) audio.current = startIntroSound(); setMuted(!sound || !audio.current); setPhase('play') }
  useEffect(() => {
    if (phase !== 'play') return
    const total = reduce.current ? 3200 : 5000
    const a = window.setTimeout(() => setPhase('leave'), total), b = window.setTimeout(() => { finish() }, total + 600)
    return () => { clearTimeout(a); clearTimeout(b) }
  }, [phase])
  const skip = () => { if (completed.current) return; setPhase('leave'); window.setTimeout(finish, 350) }
  const toggleMute = () => { const m = !muted; setMuted(m); audio.current?.setMuted(m) }

  if (phase === 'gate') return <div className="nx-intro gate">
    <div className="nx-gate-glow" />
    <div className="nx-gate-card">
      <NexusMark className="nx-gate-mark" />
      <button className="nx-gate-btn" onClick={() => begin(true)} autoFocus><Play size={16} fill="currentColor" />Tap to enter</button>
      <button className="nx-gate-quiet" onClick={() => begin(false)}>Enter without sound</button>
    </div>
    <div className="nx-intro-credit">{CREDIT}</div>
  </div>

  return <div className={`nx-intro ${phase}${reduce.current ? ' reduce' : ''}`}>
    {!reduce.current && <CubeCanvas />}
    <div className="nx-intro-stage">
      <svg className="nx-intro-tri" viewBox="-10 -20 260 250" aria-hidden="true">
        <defs><linearGradient id="itg" x1="0.2" y1="0" x2="0.9" y2="1"><stop offset="0" stopColor="#6fd6ff" /><stop offset=".5" stopColor="#d4d6f4" /><stop offset="1" stopColor="#a24dff" /></linearGradient><filter id="itb" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6" /></filter></defs>
        <path className="glow" d={TRIANGLE} pathLength={1} stroke="url(#itg)" filter="url(#itb)" />
        <path className="line" d={TRIANGLE} pathLength={1} stroke="url(#itg)" />
        <path className="trace" d={TRIANGLE} pathLength={1} />
      </svg>
      <div className="nx-intro-word"><img src="/brand/wordmark-dark.png" alt="NEXUS" draggable={false} /></div>
      <p className="nx-intro-tag">BUSINESS WORKSPACE</p>
    </div>
    <div className="nx-intro-credit late">{CREDIT}</div>
    <div className="nx-intro-ctrl">
      <button onClick={toggleMute} aria-label={muted ? 'Sound off' : 'Sound on'}>{muted ? <VolumeX size={16} /> : <Volume2 size={16} />}</button>
      <button onClick={skip}>Skip</button>
    </div>
    <div className="nx-intro-bar"><i /></div>
  </div>
}
