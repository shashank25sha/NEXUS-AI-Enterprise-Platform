/* Intro soundtrack, synthesised with the Web Audio API: no audio files, no licensing.
   Timeline (seconds): 0 rising whoosh, 0.8 low drone, 1.4 to 3.9 digital ticks while the cube builds,
   4.3 impact, 4.7 chord and chime as the logo appears, ends about 8. */

export type IntroAudio = { stop: () => void; setMuted: (m: boolean) => void }

function noiseBuffer(ctx: BaseAudioContext, seconds = 2) {
  const buf = ctx.createBuffer(1, Math.floor(ctx.sampleRate * seconds), ctx.sampleRate)
  const d = buf.getChannelData(0)
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1
  return buf
}

/** Schedules the whole score on any (real or offline) audio context. */
export function buildScore(ctx: BaseAudioContext, out: AudioNode, t0: number) {
  const noise = noiseBuffer(ctx)
  const env = (g: GainNode, t: number, peak: number, attack: number, decay: number) => {
    g.gain.setValueAtTime(0.0001, t)
    g.gain.exponentialRampToValueAtTime(peak, t + attack)
    g.gain.exponentialRampToValueAtTime(0.0001, t + attack + decay)
  }
  const tone = (type: OscillatorType, f: number, t: number, peak: number, attack: number, decay: number, dest: AudioNode = out) => {
    const o = ctx.createOscillator(), g = ctx.createGain()
    o.type = type; o.frequency.setValueAtTime(f, t); o.connect(g); g.connect(dest); env(g, t, peak, attack, decay)
    o.start(t); o.stop(t + attack + decay + 0.1)
  }
  // 1. rising whoosh
  {
    const s = ctx.createBufferSource(); s.buffer = noise; s.loop = true
    const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.Q.value = 1.1
    f.frequency.setValueAtTime(220, t0); f.frequency.exponentialRampToValueAtTime(3800, t0 + 1.5)
    const g = ctx.createGain(); g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(0.22, t0 + 1.1); g.gain.exponentialRampToValueAtTime(0.0001, t0 + 1.7)
    s.connect(f); f.connect(g); g.connect(out); s.start(t0); s.stop(t0 + 1.8)
  }
  // 2. low drone
  for (const [f, type, peak] of [[55, 'sawtooth', 0.05], [55.45, 'sawtooth', 0.05], [27.5, 'sine', 0.12]] as [number, OscillatorType, number][]) {
    const o = ctx.createOscillator(), lp = ctx.createBiquadFilter(), g = ctx.createGain()
    o.type = type; o.frequency.value = f; lp.type = 'lowpass'; lp.frequency.value = 240
    g.gain.setValueAtTime(0.0001, t0 + 0.8); g.gain.exponentialRampToValueAtTime(peak, t0 + 2.6); g.gain.setValueAtTime(peak, t0 + 4.2); g.gain.exponentialRampToValueAtTime(0.0001, t0 + 6.4)
    o.connect(lp); lp.connect(g); g.connect(out); o.start(t0 + 0.8); o.stop(t0 + 6.5)
  }
  // 3. ticks while the cube builds
  const scale = [880, 1046.5, 1318.5, 1568, 1760, 2093]
  for (let t = 1.4; t < 3.9; t += 0.11) tone('sine', scale[Math.floor(Math.random() * scale.length)], t0 + t, 0.03, 0.004, 0.08)
  // 4. impact
  {
    const o = ctx.createOscillator(), g = ctx.createGain()
    o.type = 'sine'; o.frequency.setValueAtTime(150, t0 + 4.3); o.frequency.exponentialRampToValueAtTime(38, t0 + 5.0)
    g.gain.setValueAtTime(0.0001, t0 + 4.3); g.gain.exponentialRampToValueAtTime(0.45, t0 + 4.32); g.gain.exponentialRampToValueAtTime(0.0001, t0 + 5.4)
    o.connect(g); g.connect(out); o.start(t0 + 4.3); o.stop(t0 + 5.5)
    const s = ctx.createBufferSource(); s.buffer = noise
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 900
    const ng = ctx.createGain(); env(ng, t0 + 4.3, 0.18, 0.004, 0.4)
    s.connect(lp); lp.connect(ng); ng.connect(out); s.start(t0 + 4.3); s.stop(t0 + 4.9)
  }
  // 5. shimmer + chord + chime for the logo reveal
  {
    const s = ctx.createBufferSource(); s.buffer = noise; s.loop = true
    const hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 6500
    const g = ctx.createGain(); env(g, t0 + 4.5, 0.035, 0.4, 1.4)
    s.connect(hp); hp.connect(g); g.connect(out); s.start(t0 + 4.5); s.stop(t0 + 6.5)
  }
  for (const f of [164.81, 246.94, 329.63]) tone('sine', f, t0 + 4.7, 0.05, 0.25, 3.2)
  ;[659.25, 987.77, 1318.5, 1661.2].forEach((f, i) => { tone('triangle', f, t0 + 4.75 + i * 0.17, 0.09, 0.01, 1.8); tone('sine', f * 2, t0 + 4.75 + i * 0.17, 0.025, 0.01, 1.2) })
}

/** Starts the soundtrack. Must be called from a user gesture (a tap or click) so the browser allows audio. */
export function startIntroSound(): IntroAudio | null {
  const AC: typeof AudioContext | undefined = window.AudioContext || (window as any).webkitAudioContext
  if (!AC) return null
  try {
    const ctx = new AC()
    let stopped = false
    void ctx.resume()
    const master = ctx.createGain(); master.gain.value = 0.9
    const comp = ctx.createDynamicsCompressor(); master.connect(comp); comp.connect(ctx.destination)
    buildScore(ctx, master, ctx.currentTime + 0.05)
    return {
      setMuted: m => master.gain.setTargetAtTime(m ? 0 : 0.9, ctx.currentTime, 0.05),
      stop: () => {
        if (stopped) return
        stopped = true
        try { master.gain.setTargetAtTime(0, ctx.currentTime, 0.04) } catch { /* already closed */ }
        window.setTimeout(() => { if (ctx.state !== 'closed') void ctx.close().catch(() => undefined) }, 300)
      },
    }
  } catch { return null }
}
