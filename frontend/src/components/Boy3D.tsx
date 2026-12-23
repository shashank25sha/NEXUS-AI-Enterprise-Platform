import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'

export type BoyPose = 'idle' | 'wave' | 'cover' | 'think' | 'celebrate' | 'no'

type Props = {
  pose?: BoyPose
  /** Normalised look direction (-1..1). When omitted the character follows the mouse pointer. */
  look?: { x: number; y: number } | null
  /** 'full' shows the whole character on a platform, 'bust' crops to head and torso. */
  framing?: 'full' | 'bust'
  className?: string
  onReady?: () => void
}

type Joints = {
  rSx: number; rSz: number; rEx: number; rEz: number
  lSx: number; lSz: number; lEx: number; lEz: number
  hRx: number; hRy: number; hRz: number
  jump: number; bodyRy: number; eyeX: number; eyeY: number; brow: number; mouth: number
}
const REST: Joints = { rSx: 0, rSz: 0.1, rEx: -0.12, rEz: 0, lSx: 0, lSz: -0.1, lEx: -0.12, lEz: 0, hRx: 0, hRy: 0, hRz: 0, jump: 0, bodyRy: 0, eyeX: 0, eyeY: 0, brow: 0, mouth: 1 }

function targetsFor(pose: BoyPose, t: number): Partial<Joints> {
  switch (pose) {
    case 'wave':
      return { rSz: 2.62, rSx: 0, rEz: 0.35 + Math.sin(t * 9) * 0.55, rEx: 0, hRz: -0.07, brow: 0.35, mouth: 1.25 }
    case 'cover':
      return { rSx: -1.25, lSx: -1.25, rSz: -0.5, lSz: 0.5, rEx: -1.95, lEx: -1.95, hRx: 0.06, mouth: 0.8 }
    case 'think':
      return { rSx: -0.85, rSz: -0.2, rEx: -2.15, hRz: 0.14, hRy: -0.18, eyeX: -0.6, eyeY: 0.55, brow: 0.25, mouth: 0.55 }
    case 'celebrate':
      return { rSz: 2.75 + Math.sin(t * 12) * 0.12, lSz: -2.75 - Math.sin(t * 12 + 1) * 0.12, rEz: 0.2, lEz: -0.2, rEx: 0, lEx: 0, jump: Math.abs(Math.sin(t * 6.5)) * 0.32, brow: 0.5, mouth: 1.6 }
    case 'no':
      return { hRy: Math.sin(t * 15) * 0.42, brow: -0.3, mouth: 0.45 }
    default:
      return {}
  }
}

const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt))

function radialTexture(stops: [number, string][], size = 256) {
  const c = document.createElement('canvas'); c.width = c.height = size
  const g = c.getContext('2d')!; const grd = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2)
  stops.forEach(([o, col]) => grd.addColorStop(o, col)); g.fillStyle = grd; g.fillRect(0, 0, size, size)
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; return tex
}

export default function Boy3D({ pose = 'idle', look = null, framing = 'full', className, onReady }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const poseRef = useRef<BoyPose>(pose)
  const lookRef = useRef(look)
  const [failed, setFailed] = useState(false)
  poseRef.current = pose
  lookRef.current = look

  useEffect(() => {
    const el = host.current
    if (!el) return
    let renderer: THREE.WebGLRenderer
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' })
    } catch { setFailed(true); return }
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.05
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block;touch-action:none'
    el.appendChild(renderer.domElement)

    const isLight = document.documentElement.dataset.theme === 'light'
    const scene = new THREE.Scene()
    const bust = framing === 'bust'
    const camera = new THREE.PerspectiveCamera(bust ? 26 : 30, 1, 0.1, 60)
    if (bust) { camera.position.set(0, 2.3, 7.4); camera.lookAt(0, 2.0, 0) } else { camera.position.set(0, 1.9, 8.8); camera.lookAt(0, 1.62, 0) }

    scene.add(new THREE.HemisphereLight(isLight ? 0xffffff : 0xbfd4ff, isLight ? 0xb9c6e6 : 0x1e1f22, isLight ? 1.25 : 0.85))
    const key = new THREE.DirectionalLight(0xffffff, isLight ? 2.1 : 2.4); key.position.set(3, 5, 5); scene.add(key)
    const rimB = new THREE.DirectionalLight(0xd6f25b, 2.6); rimB.position.set(-5, 3, -3); scene.add(rimB)
    const rimV = new THREE.DirectionalLight(0xb9b0f2, 2.6); rimV.position.set(5, 2, -3); scene.add(rimV)

    const std = (color: number | string, rough = 0.6, metal = 0) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal })
    const skin = std('#e0a47c', 0.62), skinDeep = std('#cf8f68', 0.7)
    const hoodie = std('#a79df0', 0.55), hoodieDark = std('#8379dd', 0.6)
    const pants = std('#1e1f22', 0.7), shoe = std('#d6f25b', 0.45), sole = std('#1e1f22', 0.6)
    const hair = std('#17122b', 0.45), white = std('#f6f8ff', 0.35)

    const root = new THREE.Group(); scene.add(root)
    const char = new THREE.Group(); root.add(char)
    const add = (parent: THREE.Object3D, geo: THREE.BufferGeometry, mat: THREE.Material, pos: [number, number, number] = [0, 0, 0], scale: [number, number, number] = [1, 1, 1]) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(...pos); m.scale.set(...scale); parent.add(m); return m
    }

    // platform + glow + contact shadow
    if (!bust) {
      const plat = new THREE.Group(); root.add(plat)
      add(plat, new THREE.CylinderGeometry(1.55, 1.7, 0.1, 64), std('#0c1328', 0.5, 0.4), [0, -0.05, 0])
      const ring = add(plat, new THREE.TorusGeometry(1.62, 0.028, 12, 96), new THREE.MeshBasicMaterial({ color: 0xd6f25b }), [0, 0.002, 0]); ring.rotation.x = Math.PI / 2
      const ring2 = add(plat, new THREE.TorusGeometry(1.2, 0.012, 8, 96), new THREE.MeshBasicMaterial({ color: 0xb9b0f2, transparent: true, opacity: 0.75 }), [0, 0.006, 0]); ring2.rotation.x = Math.PI / 2
      const glow = new THREE.Mesh(new THREE.CircleGeometry(2.5, 48), new THREE.MeshBasicMaterial({ map: radialTexture(isLight ? [[0, 'rgba(70,120,255,.30)'], [0.55, 'rgba(120,100,255,.10)'], [1, 'rgba(80,100,255,0)']] : [[0, 'rgba(214,242,91,.5)'], [0.5, 'rgba(185,176,242,.16)'], [1, 'rgba(214,242,91,0)']]), transparent: true, depthWrite: false, blending: isLight ? THREE.NormalBlending : THREE.AdditiveBlending }))
      glow.rotation.x = -Math.PI / 2; glow.position.y = -0.04; plat.add(glow)
    }
    const shadow = new THREE.Mesh(new THREE.CircleGeometry(1.1, 32), new THREE.MeshBasicMaterial({ map: radialTexture([[0, 'rgba(0,0,0,.5)'], [1, 'rgba(0,0,0,0)']]), transparent: true, depthWrite: false }))
    shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.012; root.add(shadow)

    // legs + shoes
    const legs: THREE.Group[] = []
    for (const s of [-1, 1]) {
      const leg = new THREE.Group(); leg.position.set(s * 0.22, 0.95, 0); char.add(leg); legs.push(leg)
      add(leg, new THREE.CapsuleGeometry(0.19, 0.5, 8, 16), pants, [0, -0.38, 0])
      add(leg, new THREE.SphereGeometry(0.27, 24, 16), shoe, [0, -0.8, 0.1], [0.95, 0.55, 1.45])
      add(leg, new THREE.SphereGeometry(0.27, 24, 8), sole, [0, -0.9, 0.1], [0.97, 0.12, 1.47])
    }

    // torso
    const torso = new THREE.Group(); torso.position.y = 1.55; char.add(torso)
    add(torso, new THREE.CapsuleGeometry(0.52, 0.5, 10, 24), hoodie, [0, 0, 0], [1, 1, 0.8])
    add(torso, new THREE.TorusGeometry(0.5, 0.07, 10, 40), hoodieDark, [0, -0.42, 0], [1, 1, 0.8]).rotation.x = Math.PI / 2
    add(torso, new THREE.SphereGeometry(0.44, 24, 16), hoodieDark, [0, 0.46, -0.16], [1.05, 0.55, 0.8])
    add(torso, new THREE.CylinderGeometry(0.012, 0.012, 0.3, 8), white, [-0.1, 0.26, 0.4])
    add(torso, new THREE.CylinderGeometry(0.012, 0.012, 0.3, 8), white, [0.1, 0.26, 0.4])
    const logo = new THREE.Mesh(new THREE.PlaneGeometry(0.46, 0.46), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false }))
    logo.position.set(0, -0.02, 0.425); torso.add(logo)
    new THREE.TextureLoader().load('/brand/mark-chest.png', tex => { tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4; (logo.material as THREE.MeshBasicMaterial).map = tex; (logo.material as THREE.MeshBasicMaterial).needsUpdate = true })
    add(torso, new THREE.CylinderGeometry(0.13, 0.15, 0.2, 16), skin, [0, 0.55, 0.04])

    // arms
    const mkArm = (s: number) => {
      const shoulder = new THREE.Group(); shoulder.position.set(s * 0.64, 0.3, 0); torso.add(shoulder)
      add(shoulder, new THREE.SphereGeometry(0.17, 20, 16), hoodie)
      add(shoulder, new THREE.CapsuleGeometry(0.15, 0.36, 8, 16), hoodie, [0, -0.3, 0])
      const elbow = new THREE.Group(); elbow.position.set(0, -0.58, 0); shoulder.add(elbow)
      add(elbow, new THREE.SphereGeometry(0.145, 18, 14), hoodie)
      add(elbow, new THREE.CapsuleGeometry(0.13, 0.3, 8, 16), hoodie, [0, -0.25, 0])
      add(elbow, new THREE.TorusGeometry(0.125, 0.035, 8, 20), hoodieDark, [0, -0.45, 0]).rotation.x = Math.PI / 2
      add(elbow, new THREE.SphereGeometry(0.15, 20, 16), skin, [0, -0.56, 0])
      return { shoulder, elbow }
    }
    const armR = mkArm(1), armL = mkArm(-1)

    // head
    const head = new THREE.Group(); head.position.y = 2.42; char.add(head)
    add(head, new THREE.SphereGeometry(0.64, 40, 32), skin, [0, 0, 0], [1, 1.03, 0.97])
    const cap = add(head, new THREE.SphereGeometry(0.675, 40, 28, 0, Math.PI * 2, 0, Math.PI * 0.43), hair, [0, 0.03, -0.03], [1, 1.03, 1]); cap.rotation.x = -0.32
    for (const [x, y, z, r] of [[-0.34, 0.54, 0.34, 0.19], [-0.12, 0.6, 0.34, 0.21], [0.12, 0.62, 0.32, 0.21], [0.34, 0.55, 0.3, 0.19], [0.02, 0.76, 0.16, 0.24]] as [number, number, number, number][])
      add(head, new THREE.SphereGeometry(r, 20, 16), hair, [x, y, z], [1, 0.85, 0.9])
    for (const s of [-1, 1]) add(head, new THREE.SphereGeometry(0.13, 16, 12), skinDeep, [s * 0.64, -0.02, 0], [0.5, 1, 0.8])
    const eyes: { g: THREE.Group; pupil: THREE.Mesh }[] = []
    for (const s of [-1, 1]) {
      const g = new THREE.Group(); g.position.set(s * 0.23, 0.04, 0.55); head.add(g)
      add(g, new THREE.SphereGeometry(0.135, 24, 18), white, [0, 0, 0], [1, 1.12, 0.62])
      const pupil = add(g, new THREE.SphereGeometry(0.078, 20, 16), std('#2a1a12', 0.3), [0, 0, 0.065])
      add(pupil, new THREE.SphereGeometry(0.026, 10, 8), new THREE.MeshBasicMaterial({ color: 0xffffff }), [0.025, 0.03, 0.06])
      eyes.push({ g, pupil })
    }
    const brows: THREE.Mesh[] = []
    for (const s of [-1, 1]) { const b = add(head, new THREE.CapsuleGeometry(0.022, 0.15, 4, 8), hair, [s * 0.23, 0.27, 0.57]); b.rotation.z = Math.PI / 2 + s * 0.1; brows.push(b) }
    add(head, new THREE.SphereGeometry(0.065, 16, 12), skinDeep, [0, -0.1, 0.63], [1, 0.9, 0.9])
    const mouth = add(head, new THREE.TorusGeometry(0.13, 0.024, 8, 28, Math.PI), std('#8a3a34', 0.5), [0, -0.27, 0.58]); mouth.rotation.z = Math.PI
    for (const s of [-1, 1]) add(head, new THREE.CircleGeometry(0.09, 20), new THREE.MeshBasicMaterial({ color: 0xff7a8c, transparent: true, opacity: 0.28 }), [s * 0.37, -0.17, 0.53]).lookAt(s * 0.9, -0.17, 2)

    // animation state
    const J: Joints = { ...REST }
    let blink = 0, nextBlink = 1.5 + Math.random() * 2
    const ptr = { x: 0, y: 0 }
    const onMove = (e: PointerEvent) => {
      const r = el.getBoundingClientRect()
      ptr.x = THREE.MathUtils.clamp((e.clientX - (r.left + r.width / 2)) / (window.innerWidth * 0.5), -1, 1)
      ptr.y = THREE.MathUtils.clamp((e.clientY - (r.top + r.height * 0.3)) / (window.innerHeight * 0.5), -1, 1)
    }
    window.addEventListener('pointermove', onMove, { passive: true })

    const resize = () => {
      const w = el.clientWidth || 1, h = el.clientHeight || 1
      renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix()
    }
    const ro = new ResizeObserver(resize); ro.observe(el); resize()

    const clock = new THREE.Clock(); let raf = 0, t = 0, firstFrame = true
    const frame = () => {
      raf = requestAnimationFrame(frame)
      const dt = Math.min(clock.getDelta(), 0.05); t += reduceMotion ? 0 : dt
      const tg = { ...REST, ...targetsFor(poseRef.current, t) }
      const L = lookRef.current ?? ptr
      const keys = Object.keys(J) as (keyof Joints)[]
      for (const k of keys) J[k] = damp(J[k], tg[k], k === 'jump' ? 18 : 9, dt)

      const breathe = reduceMotion ? 0 : Math.sin(t * 1.7)
      char.position.y = J.jump + breathe * 0.014
      torso.scale.set(1 + breathe * 0.008, 1 + breathe * 0.012, 1)
      char.rotation.y = damp(char.rotation.y, L.x * 0.28 + J.bodyRy, 4, dt)
      head.rotation.y = damp(head.rotation.y, L.x * 0.55 + J.hRy, 8, dt)
      head.rotation.x = damp(head.rotation.x, L.y * 0.32 + J.hRx, 8, dt)
      head.rotation.z = J.hRz + (reduceMotion ? 0 : Math.sin(t * 1.1) * 0.015)
      armR.shoulder.rotation.set(J.rSx, 0, J.rSz); armR.elbow.rotation.set(J.rEx, 0, J.rEz)
      armL.shoulder.rotation.set(J.lSx, 0, J.lSz); armL.elbow.rotation.set(J.lEx, 0, J.lEz)
      if (!reduceMotion && poseRef.current === 'idle') { armR.shoulder.rotation.z += Math.sin(t * 1.7) * 0.02; armL.shoulder.rotation.z -= Math.sin(t * 1.7) * 0.02 }

      // blinking (eyes stay shut while covering)
      nextBlink -= dt
      if (nextBlink <= 0) { blink = 0.16; nextBlink = 2.2 + Math.random() * 3.2 }
      blink = Math.max(0, blink - dt)
      const closed = poseRef.current === 'cover' ? 1 : blink > 0 ? Math.sin((blink / 0.16) * Math.PI) : 0
      for (const e of eyes) {
        e.g.scale.y = Math.max(0.08, 1 - closed * 0.92)
        e.pupil.position.x = damp(e.pupil.position.x, (L.x * 0.7 + J.eyeX) * 0.05, 10, dt)
        e.pupil.position.y = damp(e.pupil.position.y, (-L.y * 0.5 + J.eyeY) * 0.05, 10, dt)
      }
      brows.forEach((b, i) => { b.position.y = 0.27 + J.brow * 0.06; b.rotation.z = Math.PI / 2 + (i ? 1 : -1) * 0.1 + (i ? -1 : 1) * J.brow * 0.12 })
      mouth.scale.set(1 + (J.mouth - 1) * 0.15, J.mouth, 1)
      renderer.render(scene, camera)
      if (firstFrame) { firstFrame = false; onReady?.() }
    }
    frame()

    return () => {
      cancelAnimationFrame(raf); ro.disconnect(); window.removeEventListener('pointermove', onMove)
      scene.traverse(o => { const m = o as THREE.Mesh; if (m.geometry) m.geometry.dispose(); const mat = m.material as THREE.Material | THREE.Material[] | undefined; if (mat) (Array.isArray(mat) ? mat : [mat]).forEach(x => { (x as THREE.MeshBasicMaterial).map?.dispose(); x.dispose() }) })
      renderer.dispose(); renderer.domElement.remove()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [framing])

  if (failed) return <BoyFallback className={className} />
  return <div ref={host} className={className} role="img" aria-label="Nex, the NEXUS assistant character" />
}

/** Lightweight 2D stand-in when WebGL is not available. */
function BoyFallback({ className }: { className?: string }) {
  return <div className={className} role="img" aria-label="Nex, the NEXUS assistant">
    <svg viewBox="0 0 120 150" width="100%" height="100%" aria-hidden="true">
      <rect x="28" y="84" width="64" height="58" rx="26" fill="#2c6bff" />
      <circle cx="60" cy="52" r="34" fill="#e0a47c" />
      <path d="M26 46c2-24 20-32 36-30 18 2 32 14 32 30-10-12-26-16-40-14-12 2-22 8-28 14z" fill="#17122b" />
      <circle cx="48" cy="54" r="4" fill="#2a1a12" /><circle cx="72" cy="54" r="4" fill="#2a1a12" />
      <path d="M50 68q10 9 20 0" stroke="#8a3a34" strokeWidth="3" fill="none" strokeLinecap="round" />
    </svg>
  </div>
}
