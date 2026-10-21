import { useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { CapsuleGeometry, Color, CylinderGeometry, DynamicDrawUsage, Euler, InstancedMesh, Matrix4, MeshStandardMaterial, PlaneGeometry, Quaternion, SphereGeometry, Vector3 } from 'three'
import { merge, type Part } from './geo'
import { HIP_Y, LEG_X, SHOULDER, hatParts, headParts, legParts, torsoParts, type Garment, type HatKind, type LegStyle } from './people'
import { rng } from '../lib/rand'
import { useGame } from '../lib/store'

/**
 * The confrontation at Louza Police Station, 30 May 1925, staged rather than scattered:
 * a police line in front of the gate facing south, and a crowd packed densest at the gate
 * (Poisson-disc, min spacing 0.55), front row 1.2–1.8 from the police, ≥ 80% facing the gate,
 * students in light gowns, a few raised arms, banners at the front.
 *
 * Drawn with part-split instancing: vertex colours carry only greyscale detail and
 * instanceColor supplies the hue, so faces, hats and coats each get their own colour.
 */

export const GATE = { x: -26.5, z: -8.6 }
export const POLICE_Z = -7.7
const POLICE_XS = [-29.5, -28.3, -27.1, -25.9, -24.7, -23.5]

type Agent = {
  x: number; z: number; yaw: number; lean: number; h: number
  garment: Garment; coat: string; skin: string; hat: HatKind; hatColor: string
  beard: boolean; raised: boolean; banner: boolean; police: boolean; ph: number
}

const LIGHT = ['#d8d0bc', '#b9c0c4', '#e2dccb']
const DARK_GOWN = ['#3d4a5c', '#4a4038', '#2f3a33', '#5a4a3f']
const JACKET = ['#3d5a7a', '#5b4a3a', '#6a5a48', '#36404c', '#7d725e', '#4f5a4a']
const SKIN = ['#c99a6e', '#d4a77e', '#b98a5f', '#c4936a']

function layout(seed = 1925): Agent[] {
  const r = rng(seed)
  const out: Agent[] = []
  // police line
  POLICE_XS.forEach((x, i) => {
    const sikh = i % 2 === 0
    out.push({ x, z: POLICE_Z, yaw: 0, lean: 0, h: 1.02, garment: 'tunic', coat: sikh ? '#a08a5a' : '#2a3140', skin: sikh ? '#a8774f' : '#d4a77e',
      hat: sikh ? 'turban' : 'peaked', hatColor: sikh ? '#b3261e' : '#1d2230', beard: sikh, raised: false, banner: false, police: true, ph: r.next() * 6 })
  })
  // crowd: dart-throwing Poisson disc, densest at the gate
  const pts: { x: number; z: number }[] = []
  for (let tries = 0; tries < 30000 && pts.length < 90; tries++) {
    const x = r.range(-35, -17), z = r.range(POLICE_Z + 1.25, 3.0)
    const d = Math.hypot(x - GATE.x, (z - POLICE_Z) * 1.4)
    const density = Math.min(1, Math.max(0.1, 1.15 - d / 10))
    if (r.next() > density) continue
    if (pts.some((p) => Math.hypot(p.x - x, p.z - z) < 0.55)) continue
    pts.push({ x, z })
  }
  // front row (closest to the police) carries the banners
  const byFront = [...pts].sort((a, b) => a.z - b.z)
  const bannerSet = new Set(byFront.slice(0, 14).filter((_, i) => i % 2 === 0).slice(0, 6))
  for (const p of pts) {
    const roll = r.next()
    const garment: Garment = roll < 0.32 ? 'gown' : roll < 0.52 ? 'gown' : 'jacket'
    const light = roll < 0.32
    const coat = light ? r.pick(LIGHT) : garment === 'gown' ? r.pick(DARK_GOWN) : r.pick(JACKET)
    const hatRoll = r.next()
    const hat: HatKind = garment === 'gown' ? (hatRoll < 0.6 ? 'hair' : hatRoll < 0.8 ? 'fedora' : 'cap') : hatRoll < 0.4 ? 'cap' : hatRoll < 0.8 ? 'hair' : 'straw'
    const toGate = Math.atan2(GATE.x - p.x, GATE.z - p.z)
    out.push({
      x: p.x, z: p.z, yaw: toGate + r.range(-0.35, 0.35), lean: r.range(0.03, 0.12), h: r.range(0.94, 1.05),
      garment, coat, skin: r.pick(SKIN), hat, hatColor: hat === 'straw' ? '#c9a85c' : hat === 'hair' ? '#1d1a18' : r.pick(['#2a2420', '#1d1a18', '#3a3630']),
      beard: false, raised: !bannerSet.has(p) && r.next() < 0.11, banner: bannerSet.has(p), police: false, ph: r.next() * 6,
    })
  }
  return out
}

export const AGENTS = layout()

/** Numbers for the harness: the review's staging acceptance criteria. */
export function crowdMetrics() {
  const crowd = AGENTS.filter((a) => !a.police)
  let minSp = Infinity
  for (let i = 0; i < crowd.length; i++) for (let j = i + 1; j < crowd.length; j++) minSp = Math.min(minSp, Math.hypot(crowd[i].x - crowd[j].x, crowd[i].z - crowd[j].z))
  const facing = crowd.filter((a) => {
    const want = Math.atan2(GATE.x - a.x, GATE.z - a.z)
    return Math.abs(Math.atan2(Math.sin(a.yaw - want), Math.cos(a.yaw - want))) <= Math.PI / 4
  }).length / crowd.length
  const front = Math.min(...crowd.map((a) => a.z - POLICE_Z))
  const light = crowd.filter((a) => LIGHT.includes(a.coat)).length / crowd.length
  return { count: crowd.length, minSpacing: +minSp.toFixed(3), facing: +facing.toFixed(2), frontRow: +front.toFixed(2), light: +light.toFixed(2) }
}

// ---------- tintable geometries ----------
const bodyGeo = (g: Garment, legs?: LegStyle) => merge([
  ...torsoParts(g),
  ...(legs ? [-1, 1].flatMap((sx) => legParts(legs, '#737373', '#d9b48f').map((p): Part => ({ ...p, p: [sx * LEG_X + (p.p?.[0] ?? 0), HIP_Y + (p.p?.[1] ?? 0), p.p?.[2] ?? 0] }))) : []),
])
const ARM_LEN = 0.575
// every tintable geometry needs a (white) colour attribute, or vertexColors reads black
const sleeveGeo = merge([{ g: new CapsuleGeometry(0.045, ARM_LEN - 0.09, 4, 10), color: '#ffffff', p: [0, -ARM_LEN / 2, 0] }])
const handGeo = merge([{ g: new SphereGeometry(0.05, 10, 8), color: '#ffffff' }])
const headGeo = merge(headParts())
const beardGeo = merge([{ g: new SphereGeometry(1, 12, 8), color: '#ffffff', p: [0, 1.53, 0.045], s: [0.085, 0.07, 0.07] }])
const bannerGeo = merge([
  { g: new CylinderGeometry(0.025, 0.025, 2.7, 6), color: '#3b2a1c', p: [0, 1.35, 0] },
  { g: new PlaneGeometry(1.25, 0.78), color: '#efe9dc', p: [0.5, 2.25, 0.02] },
])

const tintMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.85 })
const plainMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.9, side: 2 })

const HATS: HatKind[] = ['hair', 'cap', 'fedora', 'straw', 'turban', 'peaked']
const hatGeos = Object.fromEntries(HATS.map((k) => [k, merge(hatParts(k))])) as Record<HatKind, ReturnType<typeof merge>>

type Slot = { key: string; geo: ReturnType<typeof merge>; idx: number[]; color: (a: Agent) => string | null; mat?: MeshStandardMaterial; shadow?: boolean }

export function Crowd() {
  const phase = useGame((s) => s.phase)
  if (phase !== 'afternoon') return null
  return <CrowdMeshes />
}

function CrowdMeshes() {
  // assign every agent to its slots (which instanced mesh, which index)
  const slots = useMemo(() => {
    const s: Record<string, Slot> = {}
    const add = (key: string, geo: Slot['geo'], color: Slot['color'], opts: Partial<Slot> = {}) => (s[key] ??= { key, geo, idx: [], color, ...opts })
    add('gown', bodyGeo('gown'), (a) => a.coat)
    add('jacket', bodyGeo('jacket', 'full'), (a) => a.coat)
    add('tunic', bodyGeo('tunic', 'puttee'), (a) => a.coat)
    add('head', headGeo, (a) => a.skin)
    add('beard', beardGeo, () => '#1f1a17')
    add('sleeve', sleeveGeo, (a) => a.coat)
    add('hand', handGeo, (a) => a.skin)
    add('banner', bannerGeo, () => null, { mat: plainMat, shadow: false })
    HATS.forEach((k) => add(`hat:${k}`, hatGeos[k], (a) => a.hatColor))
    return s
  }, [])

  // per agent: which instance of each slot it owns
  const refs = useMemo(() => {
    const own = AGENTS.map(() => ({} as Record<string, number[]>))
    const take = (key: string, ai: number, n = 1) => {
      for (let k = 0; k < n; k++) { slots[key].idx.push(ai); (own[ai][key] ??= []).push(slots[key].idx.length - 1) }
    }
    AGENTS.forEach((a, i) => {
      take(a.garment, i); take('head', i); take(`hat:${a.hat}`, i); take('sleeve', i, 2); take('hand', i, 2)
      if (a.beard) take('beard', i)
      if (a.banner) take('banner', i)
    })
    return own
  }, [slots])

  const meshes = useRef<Record<string, InstancedMesh | null>>({})

  useLayoutEffect(() => {
    const c = new Color()
    for (const slot of Object.values(slots)) {
      const m = meshes.current[slot.key]
      if (!m) continue
      m.instanceMatrix.setUsage(DynamicDrawUsage)
      slot.idx.forEach((ai, j) => { const col = slot.color(AGENTS[ai]); if (col) m.setColorAt(j, c.set(col)) })
      if (m.instanceColor) m.instanceColor.needsUpdate = true
    }
    tintMat.needsUpdate = true
  }, [slots])

  const M = useMemo(() => ({ root: new Matrix4(), a: new Matrix4(), b: new Matrix4(), q: new Quaternion(), e: new Euler(), v: new Vector3(), s: new Vector3() }), [])

  useFrame(({ clock }) => {
    const t = clock.elapsedTime
    const { root, a: arm, b: tmp, q, e, v, s } = M
    AGENTS.forEach((ag, i) => {
      const own = refs[i]
      const sway = ag.police ? 0 : Math.sin(t * 1.3 + ag.ph) * 0.06
      root.compose(v.set(ag.x, 0, ag.z), q.setFromEuler(e.set(ag.lean, ag.yaw + sway, 0, 'YXZ')), s.setScalar(ag.h))
      const put = (key: string, k: number, m: Matrix4) => meshes.current[key]?.setMatrixAt(own[key][k], m)
      put(ag.garment, 0, root); put('head', 0, root); put(`hat:${ag.hat}`, 0, root)
      if (ag.beard) put('beard', 0, root)
      ;[-1, 1].forEach((sx, k) => {
        const up = ag.raised && sx === 1
        const pump = up ? Math.sin(t * 3 + ag.ph) * 0.18 : 0
        tmp.compose(v.set(sx * SHOULDER[0], SHOULDER[1], 0), q.setFromEuler(e.set(up ? -2.75 + pump : 0, 0, up ? 0.15 : sx * 0.11)), s.set(1, 1, 1))
        arm.multiplyMatrices(root, tmp)
        put('sleeve', k, arm)
        tmp.makeTranslation(0, -ARM_LEN, 0)
        put('hand', k, tmp.premultiply(arm))
      })
      if (ag.banner) { tmp.makeTranslation(0.32, 0, 0.12); put('banner', 0, tmp.premultiply(root)) }
    })
    for (const m of Object.values(meshes.current)) if (m) m.instanceMatrix.needsUpdate = true
  })

  return (
    <group userData={{ part: 'crowd' }}>
      {Object.values(slots).filter((s) => s.idx.length > 0).map((slot) => (
        <instancedMesh key={slot.key} ref={(m) => { meshes.current[slot.key] = m }} args={[slot.geo, slot.mat ?? tintMat, slot.idx.length]}
          castShadow={slot.shadow !== false} frustumCulled={false} />
      ))}
    </group>
  )
}
