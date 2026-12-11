import { pointingHand } from './pointingHand'
import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js'
import { BoxGeometry, CylinderGeometry, CanvasTexture, Mesh as ThreeMesh, MeshStandardMaterial as StdMat, SRGBColorSpace } from 'three'
import { AnimationClip, AnimationMixer, Bone, Color, QuaternionKeyframeTrack, VectorKeyframeTrack, DoubleSide, Euler, Group, LoopRepeat, Matrix4, Quaternion, Vector3, type InstancedMesh, type AnimationAction, type Material, type Mesh, type MeshStandardMaterial, type Object3D, type SkinnedMesh } from 'three'
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { modelUrl } from './PopulationCast'
import { chen, crowd, fp, groundY, parked as kerb } from './scene'
import { AFTERNOON_CUES, CHECKPOINT, LANE, GATE, GATE_CHOICE_AT, GATE_CUES, GATEPOST, SPEAK, story, type Cue } from './day'
import { LINE_CUES, LINE_GATE_CUES, POST_CUES, POST_RICKSHAW_AT } from './bhag'
import { LINE_EYE, eyeScale } from './eyeHeight'
import { BEHIND_LINE, ESCORT, LEAFLETER, LYLE_CUES, LYLE_GATE_CUES, LYLE_ORDER, MR_CHEN_DOOR, ROWE_ASK_DIST, ROWE_BEHIND, ROWE_COMES_AT, ROWE_GATE, ROWE_HEARS_AT, STROLL_CUES, STROLL_PLACES, WU } from './lyle'
import { murmur, volley } from './sound'
import { MR_CHEN_OFFICE, OFFICE, OFFICE_SEAT } from './Office'
import { WU_HANDBILL } from './WuHandbill'
import { voiceSeconds } from './voice'
import { rng } from '../lib/rand'
import { mrChenAt, speaker } from './SpeakerFocus'
import { POLES } from './LouzaSection'

export type StoryEvent = { kind: 'checkpoint' } | { kind: 'cue'; cue: Cue } | { kind: 'gateChoice' } | { kind: 'after' } | { kind: 'rowe' }

// gown_a is left out: its waistcoat and gown layers z-fight in the Run clip (white patches as the crowd flees)
const CROWD_MODELS = ['jacket_a', 'jacket_b', 'gown_b', 'woman_a', 'woman_b'] as const
// zhou / bhag: the two playable lives as the others see them, built after their portraits on #/select
const MODELS = ['zhou', 'bhag', 'sikh', 'constable', 'rowe', 'constable_b', 'constable_c', 'gown_a', ...CROWD_MODELS] // gown_a: Mr. Chen on Lyle's day (he walks, never runs)
const CROWD_N = 26
/** Bhag Singh's place in the line (?as=bhag): the fourth Sikh constable from the west is you. */
export const BHAG_SPOT = 3
const LYLE_COP = { x: 22.2, z: 4.55 } // where he stands at the kerb (beside the searched rickshaw's seat)
const LYLE_SEARCH = { x: 21.0, z: 3.6 } // Lyle's morning: the rickshaw the constable searches, in the lane by Lyle's pavement (its hitch)
const NPC_CART = { from: 3, to: 21.2, z: -3.1 } // Bhag's morning: Zhou's rickshaw comes up the eastbound lane to the corner
const FRONT = { x: 25.8, z: -3.1 } // Zhou's noon: the rickshaw stopped at the corner in front of yours, being searched (its hitch)
const INSPECTOR = { x: -16.8, z: -8.55 } // the British inspector just behind the line, in the gap at Bhag Singh's right shoulder: in front
// of it he stood either between Bhag and the student speaking (-16.5) or in front of a rifle that went through him at the volley (-18.0) (Jenny)
const ROWE = { x: 21.0, z: 5.4 } // the sergeant, across the road at the kerb and a little west, where you can see him call to you
/** The line at the gate in the afternoon (the 1925 photograph: Sikh constables west of the pier, Chinese east). */
const LINE = [-19.0, -18.4, -17.8, -17.2, -16.4, -15.8, -15.2, -14.6].map((x, i) => ({ x, z: -8.15 + 0.35 * Math.cos(((x + 16.8) / 2.6) * 1.2), model: i === BHAG_SPOT ? 'bhag' : i < 4 ? 'sikh' : ['constable', 'constable_b', 'constable_c', 'constable_b'][i - 4] })) // three men, not one face four times
const PARK = { x: 1.0, z: -4.25, yaw: Math.PI / 2 } // your rickshaw at the kerb in the afternoon, facing east
const TRAIL = 1.7 // hitch (you) to axle, m
const LEAFLETS = 46
const LOD_NEAR = 4.5 // a packed crowd: full meshes only for the people right around you (at 7 m the gate view drew 1.2M triangles)

type Rig = { root: Group; model: Object3D; lod0: SkinnedMesh[]; lod1: SkinnedMesh[]; mixer: AnimationMixer; actions: Record<string, AnimationAction>; cur: string; data: Record<string, unknown> }

function userDataOf(scene: Object3D) {
  let d: Record<string, unknown> = {}
  scene.traverse((o) => { if (o.userData && 'variant' in o.userData) d = o.userData })
  return d
}

/** Garment tints for the crowd (same scheme as Population: atlas × tint / slot base colour, slot from `_slot`). */
const tinted = new Map<string, Material>()
function tint(src: Material, base: Record<string, string> | undefined, colours: string[] | undefined, key: string) {
  const m = src as MeshStandardMaterial
  if (m.alphaTest > 0) m.alphaToCoverage = true
  if (!colours || !base) return m
  const k = m.uuid + key
  if (tinted.has(k)) return tinted.get(k)!
  const t = m.clone()
  const ratios = [1, 2, 3, 4].map((i) => {
    const want = colours[i - 1], b = base[String(i)]
    if (!want || !b) return new Vector3(1, 1, 1)
    const cw = new Color(want), cb = new Color(b)
    return new Vector3(cw.r / Math.max(cb.r, 0.004), cw.g / Math.max(cb.g, 0.004), cw.b / Math.max(cb.b, 0.004))
  })
  t.onBeforeCompile = (sh) => {
    sh.uniforms.uTint = { value: ratios }
    sh.vertexShader = 'attribute float _slot;\nvarying float vSlot;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n\tvSlot = _slot;')
    sh.fragmentShader = 'uniform vec3 uTint[4];\nvarying float vSlot;\n' + sh.fragmentShader.replace('#include <map_fragment>',
      '#include <map_fragment>\n\tif (vSlot > 0.5) { int si = int(vSlot + 0.5) - 1; diffuseColor.rgb *= uTint[si]; }')
  }
  t.customProgramCacheKey = () => 'story-tint'
  tinted.set(k, t)
  return t
}

function makeRig(gltf: GLTF, colours?: string[], key = ''): Rig {
  const model = cloneSkinned(gltf.scene)
  const data = userDataOf(gltf.scene)
  const meshes: SkinnedMesh[] = []
  model.traverse((o) => {
    const m = o as SkinnedMesh
    if (!m.isSkinnedMesh) return
    m.frustumCulled = false
    m.castShadow = true
    m.receiveShadow = true
    m.material = tint(m.material as Material, data.slots as Record<string, string>, colours, key)
    meshes.push(m)
  })
  const mixer = new AnimationMixer(model)
  const actions: Record<string, AnimationAction> = {}
  for (const clip of gltf.animations) { const a = mixer.clipAction(clip); a.setLoop(LoopRepeat, Infinity); actions[clip.name] = a }
  const root = new Group()
  root.add(model)
  const lod1 = meshes.filter((m) => /_lod1$/.test(m.name) || /_lod1$/.test(m.parent?.name ?? ''))
  const lod0 = meshes.filter((m) => !lod1.includes(m))
  for (const m of lod1) m.visible = false
  return { root, model, lod0, lod1, mixer, actions, cur: '', data }
}

function play(r: Rig, name: string, fade = 0.3, timeScale = 1, randomStart = false) {
  const next = r.actions[name] ?? r.actions.Idle
  if (!next) return
  next.timeScale = timeScale
  if (r.cur === name) return
  const prev = r.actions[r.cur]
  next.reset().setEffectiveWeight(1)
  if (randomStart) next.time = Math.random() * next.getClip().duration
  if (prev && fade > 0) { next.fadeIn(fade); prev.fadeOut(fade) } else prev?.stop()
  next.play()
  r.cur = name
}

/** Turn a bone (in world space) so that it points along `dir`, by weight w (0 = as animated). MPFB bones run
 * along their local +Y. Used on top of the clips: the line raising its rifles, the sergeant's raised hand. */
const _cur = new Vector3(), _q = new Quaternion(), _qw = new Quaternion(), _qp = new Quaternion(), _id = new Quaternion()
function aimBone(b: Object3D | undefined, dir: Vector3, w: number) {
  if (!b || w < 1e-3) return
  b.getWorldQuaternion(_qw)
  _cur.set(0, 1, 0).applyQuaternion(_qw).normalize()
  _q.setFromUnitVectors(_cur, dir).slerp(_id, 1 - w)
  _qw.premultiply(_q)
  b.parent!.getWorldQuaternion(_qp).invert()
  b.quaternion.copy(_qp.multiply(_qw))
  b.updateMatrixWorld(true)
}
const arms = (r: Rig) => Object.fromEntries(['upperarm_l', 'lowerarm_l', 'hand_l', 'upperarm_r', 'lowerarm_r', 'hand_r'].map((n) => [n, r.model.getObjectByName(n) ?? undefined])) as Record<string, Object3D | undefined>
const _up = new Vector3()
const ease = (x: number) => { const c = Math.min(1, Math.max(0, x)); return c * c * (3 - 2 * c) }

function lod(r: Rig, d: number) {
  if (!r.lod1.length) return
  const near = d < LOD_NEAR
  for (const m of r.lod0) m.visible = near
  for (const m of r.lod1) { m.visible = !near; m.castShadow = d < 12 } // (shadows from the far crowd are lost in the street's own)
}

const PALETTE = [
  ['#3b4a5e', '#24262a'], ['#5d6470', '#222428'], ['#e3ddcf', '#2b2a28'], ['#4b4a44', '#2a2622'], ['#6c5d4c', '#2a2622'],
  ['#2f3a48', '#1f2022'], ['#7d7f7b', '#2c2a27'], ['#5f6f7c', '#26282b'], ['#3e3a34', '#24221f'], ['#a7a196', '#2a2827'],
]

type Fall = { at: number; u: number; side: 1 | -1; spin: number; bend: number }
type Agent = Rig & { m: string; x: number; z: number; yaw: number; mode: 'stand' | 'drift' | 'run' | 'gone' | 'fall' | 'down' | 'fetch' | 'carry'; speed: number; walkV: number; runV?: number; tx: number; tz: number; drifted: boolean; fall?: Fall; stepped?: boolean; lookUntil?: number }

/** How many fall at the gate: about four were killed there on the spot (police report, NCH, 東方雜誌). */
const FALLEN_N = 4
const FALL_SECONDS = 0.95
const BODY_AT = [-0.1, 0.3, 0.7, 1.1, 1.5] // m from the feet along a fallen body: checked for room before anyone falls
const LIE_LIFT = 0.15 // lying nearly face down, chest, hip and limbs hold the body this far off the ground (bone centres just above it)
const UP = new Vector3(0, 1, 0), FWD = new Vector3(0, 0, 1)
const qYaw = new Quaternion(), qRoll = new Quaternion(), qSpin = new Quaternion()
/** Where a fallen person's body runs, d m from the feet: rolled side·90° about their own forward axis, the head goes to their −side. */
const headAt = (a: { x: number; z: number; yaw: number }, side: number, d: number) => [a.x - side * d * Math.cos(a.yaw), a.z + side * d * Math.sin(a.yaw)] as const

/**
 * A lying pose for the crowd rigs, made from their own clips (there is no fall clip): the first frame of Idle,
 * turned part of the way toward Sit (hips and knees bent), as a one-key clip. Laid on its side and turned face
 * down, it reads as a person fallen, not a mannequin tipped over (and the face is mostly turned to the ground).
 */
const lieClips = new Map<string, AnimationClip>()
function lieClip(idle: AnimationClip, sit: AnimationClip, k: number) {
  const key = idle.uuid + sit.uuid + k
  if (lieClips.has(key)) return lieClips.get(key)!
  const qa = new Quaternion(), qb = new Quaternion()
  const tracks = sit.tracks.flatMap((tr) => {
    const from = idle.tracks.find((t) => t.name === tr.name)
    const n = tr.getValueSize()
    const a = from ? Array.from(from.values.slice(0, n)) : Array.from(tr.values.slice(0, n))
    const b = Array.from(tr.values.slice(0, n))
    if (tr.name.endsWith('.quaternion')) {
      qa.fromArray(a).slerp(qb.fromArray(b), k)
      return [new QuaternionKeyframeTrack(tr.name, [0], qa.toArray())]
    }
    if (tr.name.endsWith('.scale')) return []
    return [new VectorKeyframeTrack(tr.name, [0], a.map((v, i) => v + (b[i] - v) * k))]
  })
  const clip = new AnimationClip('Lie', 1, tracks)
  lieClips.set(key, clip)
  return clip
}

/** Printed sheets, for the paper under the cushion: off-white, columns of characters, a woodcut-dark block (the drawing of a man on the ground). */
function sheetTexture() {
  const c = document.createElement('canvas'); c.width = 128; c.height = 256
  const g = c.getContext('2d')!
  g.fillStyle = '#e9e1cc'; g.fillRect(0, 0, 128, 256)
  g.fillStyle = '#1d1a17'; g.font = 'bold 15px serif'
  const text = '顧正紅之血未乾同胞速起反對工部局提案我們納稅而無代表'
  for (let col = 0; col < 6; col++) for (let r = 0; r < 9; r++) g.fillText(text[(col * 9 + r) % text.length], 104 - col * 18, 22 + r * 17)
  g.fillRect(14, 182, 100, 56); g.fillStyle = '#e9e1cc'; g.fillRect(26, 214, 70, 8) // the drawing: a figure lying down, in reverse
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace
  return t
}
/**
 * Bhag Singh at the corner lifting the stopped rickshaw's cushion (cart space: the cushion spans x ±0.33, y 0.80–0.84,
 * z −1.3…−1.8; −x is the cart's right, your side when it stops eastbound). The cart's own cushion is one mesh with the cart,
 * so the lifted part is an overlay: a flap hinged along its inner edge, the dark seat board under it, and the paper on the board.
 */
/** Bhag Singh's notebook, open at today's page: the student's name in Gurmukhi under the morning's other entries. */
function notebookTexture() {
  const c = document.createElement('canvas'); c.width = 192; c.height = 256
  const g = c.getContext('2d')!
  g.fillStyle = '#ece4cf'; g.fillRect(0, 0, 192, 256)
  g.strokeStyle = 'rgba(70,90,140,0.35)'; g.lineWidth = 1
  for (let y = 28; y < 256; y += 22) { g.beginPath(); g.moveTo(8, y); g.lineTo(184, y); g.stroke() }
  g.fillStyle = 'rgba(30,30,40,0.55)'; g.font = '15px "Gurmukhi MN", "Raavi", "Noto Sans Gurmukhi", serif'
  g.fillText('੩੦ ਮਈ  ਚੈਕਿਆਂਗ ਰੋਡ', 12, 24); g.fillText('ਰਿਕਸ਼ਾ ੨੧੧੮ — ਕੁਝ ਨਹੀਂ', 12, 68); g.fillText('ਰਿਕਸ਼ਾ ੯੦੪ — ਕੁਝ ਨਹੀਂ', 12, 90)
  g.fillStyle = '#1b1b24'; g.font = 'bold 20px "Gurmukhi MN", "Raavi", "Noto Sans Gurmukhi", serif'
  g.fillText('ਚੇਨ ਲਿਆਂਗ', 14, 134)
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace
  return t
}

function cushionLift() {
  const red = new StdMat({ color: '#5a2a24', roughness: 0.9 })
  const root = new Group(); root.visible = false
  const board = new ThreeMesh(new BoxGeometry(0.13, 0.006, 0.4), new StdMat({ color: '#21160f', roughness: 0.7 })); board.position.set(-0.265, 0.843, -1.5)
  const tex = sheetTexture()
  const paperMat = [new StdMat({ color: '#d9d0b8', roughness: 0.95 }), new StdMat({ color: '#d9d0b8', roughness: 0.95 }), new StdMat({ map: tex, roughness: 0.95 }), new StdMat({ color: '#d9d0b8' }), new StdMat({ color: '#d9d0b8' }), new StdMat({ color: '#d9d0b8' })]
  const sheets = new ThreeMesh(new BoxGeometry(0.13, 0.016, 0.26), paperMat); sheets.position.set(-0.275, 0.854, -1.42); sheets.rotation.y = 0.1 // a corner of the stack showing past the cushion's edge
  const bundle = new ThreeMesh(new BoxGeometry(0.2, 0.07, 0.27), new StdMat({ color: '#33405a', roughness: 0.95 })); bundle.position.set(-0.21, 0.88, -1.5) // the cloth bundle (search)
  const towel = new ThreeMesh(new BoxGeometry(0.12, 0.02, 0.3), new StdMat({ color: '#e7e1d2', roughness: 1 })); towel.position.set(-0.265, 0.856, -1.48); towel.visible = false // (Bhag's first search: "Under her cushion, a towel")
  const hinge = new Group(); hinge.position.set(-0.2, 0.842, -1.5)
  const flap = new ThreeMesh(new BoxGeometry(0.135, 0.045, 0.4), red); flap.position.set(-0.0675, -0.02, 0)
  hinge.add(flap)
  for (const m of [board, sheets, bundle, flap]) { m.castShadow = true; m.receiveShadow = true }
  root.add(board, sheets, bundle, towel, hinge)
  return { root, hinge, sheets, bundle, towel, angle: 0 }
}

/**
 * Lyle walked out after the firing: from behind the line, out through the gap he came in by, then east along the
 * station front, past the east pier (GATEPOST) where Chen Liang sits, on a lane clear of the fallen (bodies: points
 * along each body). The first lane, from near to far, that keeps 0.55 m from all of them; the farthest if none does.
 */
/** The telegraph poles are solid: a walked path (the sergeant's escort) bends round any it would pass through, and a
 * walker inside one's radius is pushed back out of it (Jenny: the sergeant walked straight through a pole). */
const POLE_CLEAR = 0.5 // m from a pole's centre to a walker's
type Obstacle = { x: number; z: number; r: number; road?: boolean } // road: go round on the road side (+|z| away from the line)
function aroundPoles(pts: { x: number; z: number }[], extra: Obstacle[] = []) {
  const obs: Obstacle[] = [...POLES.map(([x, z]) => ({ x, z, r: POLE_CLEAR })), ...extra]
  const out = [pts[0]]
  for (let k = 1; k < pts.length; k++) {
    const a = out[out.length - 1], b = pts[k]
    const dx = b.x - a.x, dz = b.z - a.z, L2 = dx * dx + dz * dz
    let hit: Obstacle | null = null, hu = 2
    for (const o of obs) {
      const u = L2 > 1e-9 ? Math.max(0, Math.min(1, ((o.x - a.x) * dx + (o.z - a.z) * dz) / L2)) : 0
      if (u > 0.02 && u < 0.98 && Math.hypot(a.x + dx * u - o.x, a.z + dz * u - o.z) < o.r && u < hu) { hit = o; hu = u }
    }
    if (hit) { // a waypoint beside it, on the side the segment already passes (or the road side)
      const L = Math.sqrt(L2), nx = -dz / L, nz = dx / L
      let side = (a.x + dx * hu - hit.x) * nx + (a.z + dz * hu - hit.z) * nz >= 0 ? 1 : -1
      if (hit.road) side = nz * Math.sign(hit.z || -1) <= 0 ? 1 : -1 // toward the middle of the road, away from the station front
      out.push({ x: hit.x + nx * side * (hit.r + 0.15), z: hit.z + nz * side * (hit.r + 0.15) })
    }
    out.push(b)
  }
  return out
}
function pushOffPoles(p: { x: number; z: number }) {
  for (const [px, pz] of POLES) {
    const d = Math.hypot(p.x - px, p.z - pz)
    if (d < POLE_CLEAR && d > 1e-6) { p.x = px + ((p.x - px) / d) * POLE_CLEAR; p.z = pz + ((p.z - pz) / d) * POLE_CLEAR }
  }
}

function walkOut(x0: number, z0: number, bodies: { x: number; z: number }[]) {
  const clear = (a: { x: number; z: number }, b: { x: number; z: number }) => {
    let worst = Infinity
    for (let k = 0; k <= 20; k++) {
      const u = k / 20, x = a.x + (b.x - a.x) * u, z = a.z + (b.z - a.z) * u
      for (const p of bodies) worst = Math.min(worst, Math.hypot(p.x - x, p.z - z))
    }
    return worst
  }
  const gap = { x: -16.8, z: -7.3 }
  let best: { x: number; z: number }[] = [], bestC = -1
  for (const lane of [-4.8, -5.2, -4.4, -5.6, -4.0, -3.6]) { // about 2 m out from the pier: both of them in view, side by side
    const pts = [{ x: x0, z: z0 }, { x: gap.x, z: -8.7 }, gap, { x: gap.x + 0.4, z: lane }, { x: GATEPOST.x - 1.2, z: lane }, { x: GATEPOST.x + 1.6, z: lane + 0.2 }, { x: GATEPOST.x + 3.4, z: lane + 0.3 }]
    let c = Infinity
    for (let k = 2; k < pts.length; k++) c = Math.min(c, clear(pts[k - 1], pts[k]))
    if (c >= 0.55) return pts
    if (c > bestC) { bestC = c; best = pts }
  }
  return best
}

/**
 * The 3D half of Zhou Desheng's day after the hire: the rickshaw you pull (and later leave at the kerb),
 * the constable at the Chekiang Road corner, and the afternoon crowd outside Louza (26 people), which presses
 * toward the gate and breaks when the police fire. Four at the front of it fall and lie still in front of the gate (no blood,
 * no close-up, the camera does not move: restraint); the rest run. Advances story.t and emits the timed events WalkPage shows.
 */
export default function Story({ onEvent }: { onEvent: (e: StoryEvent) => void }) {
  const gltfs = useGLTF(MODELS.map(modelUrl)) as unknown as GLTF[]
  const by = useMemo(() => Object.fromEntries(MODELS.map((m, i) => [m, gltfs[i]])), [gltfs])
  const { camera, scene } = useThree()
  const fpRifle = useRef<Group>(null)
  const fpBundle = useRef<Group>(null) // Zhou: the bundle held out to the constable
  const fpHand = useRef<Group>(null), fpBook = useRef<Group>(null), fpPencil = useRef<Group>(null) // Bhag's own hand, and his notebook
  const cane = useRef<Group>(null)
  const group = useRef<Group>(null)
  const ev = useRef(onEvent); ev.current = onEvent
  const plinth = useRef<Mesh>(null)
  const rifles = useRef<InstancedMesh>(null), flashes = useRef<InstancedMesh>(null), leaflets = useRef<InstancedMesh>(null), litter = useRef<Group>(null)

  const sim = useMemo(() => {
    // --- the cart: Zhou Desheng's rig, his puller folded away when you are him (Bhag's morning shows him pulling it)
    const cart = makeRig(by.zhou)
    let pelvis: Bone | null = null
    const wheels: { bone: Bone; rest: Quaternion; axis: Vector3 }[] = []
    cart.model.updateMatrixWorld(true)
    cart.model.traverse((o) => {
      const b = o as Bone
      if (!b.isBone) return
      if (b.name === 'pelvis') pelvis = b
      if (/^wheel_[lr]$/.test(b.name)) wheels.push({ bone: b, rest: b.quaternion.clone(), axis: new Vector3(1, 0, 0).applyQuaternion(b.getWorldQuaternion(new Quaternion()).invert()) })
    })
    for (const m of [...cart.lod0, ...cart.lod1]) m.castShadow = true
    play(cart, 'PullIdle', 0)
    // the model's seat point put him at the front edge of the cushion with the cushion through his waist (Jenny, 6 Dec):
    // measured in the game, his Sit clip puts his hips only 0.26 m above his root, so at 0.45 they were 9 cm under the
    // cushion top (0.84) and his feet under the footboard. Up 23 cm (hips ~0.94, feet just over the board) and back 15 cm
    const seat = new Vector3(...((cart.data.seat as number[]) ?? [0, 0.45, -1.5])).add(new Vector3(0, 0.23, -0.15))
    const wheelR = Number(cart.data.wheel_r) || 0.55
    const lift = cushionLift(); cart.root.add(lift.root)

    // --- the constable at the corner, Bhag Singh (Zhou's and Lyle's days), and the sergeant across the road (Bhag's)
    const cop = makeRig(by.bhag)
    const copBundle = new ThreeMesh(new BoxGeometry(0.2, 0.07, 0.27), new StdMat({ color: '#33405a', roughness: 0.95 })); copBundle.visible = false
    const copBook = new ThreeMesh(new BoxGeometry(0.09, 0.012, 0.13), new StdMat({ color: '#2a2622', roughness: 0.8 })); copBook.visible = false
    cop.model.getObjectByName('hand_l')?.add(copBundle); copBundle.position.set(0, 0.09, 0.05)
    cop.model.getObjectByName('hand_r')?.add(copBook); copBook.position.set(0, 0.08, 0.03)
    // Zhou's lane ("you turn into the mouth of a lane ... throw the bundle behind a stack of baskets ... a boy is already picking up
    // the sheets and reading them"): an alley between two shopfronts on the north side, west of the corner
    const lane = new Group(); lane.visible = false
    const dark = new StdMat({ color: '#17130f', roughness: 1 }), wicker = new StdMat({ color: '#8a6a3a', roughness: 0.95 })
    const mouth = new ThreeMesh(new BoxGeometry(1.7, 4.2, 0.2), dark); mouth.position.set(LANE.x, 0.12 + 2.1, -8.62)
    lane.add(mouth)
    for (const [bx, by2, bz, r] of [[LANE.x - 1.0, 0.27, -7.95, 0.26], [LANE.x - 1.0, 0.57, -7.95, 0.24], [LANE.x - 1.0, 0.85, -7.95, 0.22], [LANE.x - 0.45, 0.27, -8.1, 0.25], [LANE.x - 1.6, 0.27, -7.7, 0.22]] as const) {
      const b = new ThreeMesh(new CylinderGeometry(r, r * 0.85, 0.3, 14), wicker); b.position.set(bx, by2, bz); b.castShadow = true; b.receiveShadow = true; lane.add(b)
    }
    const thrown = new ThreeMesh(new BoxGeometry(0.2, 0.07, 0.27), new StdMat({ color: '#33405a', roughness: 0.95 })); thrown.castShadow = true; thrown.visible = false
    lane.add(thrown)
    const boy = makeRig(by.jacket_a, ['#6a5a48', '#2d2a26'], 'boy')
    boy.root.scale.setScalar(0.74); play(boy, 'Sit', 0, 1, true)
    boy.root.position.set(LANE.x - 1.6, 0.3, -7.7); boy.root.rotation.y = 0.5
    const boySheet = new ThreeMesh(new BoxGeometry(0.2, 0.004, 0.28), new StdMat({ map: sheetTexture(), roughness: 0.95 })); boySheet.position.set(0, 0.62, 0.3); boySheet.rotation.x = -0.9
    boy.root.add(boySheet); boy.root.visible = false
    lane.add(boy.root)
    cop.root.scale.setScalar(eyeScale(cop.model, LINE_EYE)) // as tall as he is in the line, and as you are on his day
    play(cop, 'Watch', 0, 1, true)
    const cart2 = makeRig(by.zhou) // Zhou's noon: the rickshaw in front of yours, its own puller between the shafts
    play(cart2, 'PullIdle', 0, 1, true)
    const lift2 = cushionLift(); cart2.root.add(lift2.root)
    // Bhag's morning, the first rickshaw: an old woman with a basket of eggs on her lap (the same cart as Zhou's noon uses)
    const woman = makeRig(by.woman_b, ['#4a4440', '#2a2826'], 'oldwoman')
    play(woman, 'Sit', 0, 1, true)
    const basket = new ThreeMesh(new BoxGeometry(0.3, 0.13, 0.22), new StdMat({ color: '#9a7a4a', roughness: 0.95 })); basket.position.set(0, 0.36, 0.24)
    const eggs = new ThreeMesh(new BoxGeometry(0.26, 0.03, 0.18), new StdMat({ color: '#e8dcc4', roughness: 0.8 })); eggs.position.set(0, 0.43, 0.24)
    woman.root.add(basket, eggs)
    const insp = makeRig(by.rowe) // the inspector who shouts "Stop" and gives the order (Zhou's and Bhag's afternoons)
    play(insp, 'Watch', 0, 1, true)
    insp.root.position.set(INSPECTOR.x, 0.12, INSPECTOR.z); insp.root.rotation.y = 0.2
    const rowe = makeRig(by.rowe) // Sergeant Rowe: the constable's uniform with a European face (rowe.glb)
    play(rowe, 'Watch', 0, 1, true)
    // what he carries when he comes across for the bundle: it in his left hand, his notebook in his right (Bhag's search)
    const roweBundle = new ThreeMesh(new BoxGeometry(0.2, 0.07, 0.27), new StdMat({ color: '#33405a', roughness: 0.95 })); roweBundle.visible = false
    const roweBook = new ThreeMesh(new BoxGeometry(0.09, 0.012, 0.13), new StdMat({ color: '#2a2622', roughness: 0.8 })); roweBook.visible = false
    rowe.model.getObjectByName('hand_l')?.add(roweBundle); roweBundle.position.set(0, 0.09, 0.05)
    rowe.model.getObjectByName('hand_r')?.add(roweBook); roweBook.position.set(0, 0.08, 0.03)
    rowe.root.position.set(ROWE.x, 0.12, ROWE.z)
    // --- Edward Lyle's day: Mr. Chen, the comprador's clerk (grey summer gown, black waistcoat), and Mr. Wu, the dealer
    const mrChen = makeRig(by.gown_a, ['#9d988c', '', '', '#22201f'], 'mrchen')
    play(mrChen, 'Idle', 0, 1, true)
    const wu = makeRig(by.gown_b, ['#3b342d', '', '#1e1c1a'], 'wu')
    play(wu, 'IdleB', 0, 1, true)
    wu.root.position.set(WU.x, 0.12, WU.z); wu.root.rotation.y = Math.PI

    // --- the crowd: 30 people between the gate and the road, packed toward the station
    const R = rng(1925)
    const agents: Agent[] = []
    let tries = 0
    while (agents.length < CROWD_N && tries++ < 4000) {
      const x = R.range(-22.5, -4.5), z = R.range(-7.8, -1.2) // clear of the façades (z −8.6)
      if (Math.hypot(x - SPEAK.x, z - SPEAK.z) < 1.4) continue // room for the speaker
      if (agents.some((a) => Math.hypot(a.x - x, a.z - z) < 0.95)) continue
      if (z < -5.9 && x > -20.4 && x < -13.4) continue // a yard of street stays between the crowd and the line
      if (story.as === 'lyle' && z < -6.6 && x > -13.4) continue // Lyle's day: along the shop fronts the crowd leaves a foreigner room to pass
      const m = R.pick(CROWD_MODELS)
      const pal = R.pick(PALETTE)
      const r = makeRig(by[m], [pal[0], pal[1]], pal.join())
      const walks = (() => { try { return JSON.parse(String(r.data.walks ?? '{}')) as Record<string, { v?: number }> } catch { return {} } })()
      const a: Agent = { ...r, m, x, z, yaw: 0, mode: 'stand', speed: 0, walkV: Number(r.data.walk_speed) || 1.1, runV: r.actions.Run ? walks.Run?.v || 3.2 : undefined, tx: x, tz: z, drifted: false }
      play(a, R.next() < 0.3 ? 'IdleB' : 'Idle', 0, 0.9 + R.next() * 0.2, true)
      agents.push(a)
    }
    const circles = agents.map((a) => ({ x: a.x, z: a.z, r: 0.28 }))
    // --- the line at the gate, rifles at the order beside them
    // each scaled so his eyes are at Bhag Singh's height (the MPFB Sikh model stood 40 cm taller, the Chinese constable 5 cm shorter)
    const line = LINE.map((l) => { const r = makeRig(by[l.model]); r.root.scale.setScalar(eyeScale(r.model, LINE_EYE)); play(r, 'Watch', 0, 1, true); r.root.position.set(l.x, 0.12, l.z); return r })
    for (const l of LINE) circles.push({ x: l.x, z: l.z, r: 0.3 })
    circles.push({ x: INSPECTOR.x, z: INSPECTOR.z, r: 0.3 })
    if (story.as === 'bhag') line[BHAG_SPOT].root.visible = false // you stand there
    const lineArms = line.map(arms), roweArms = arms(rowe), inspArms = arms(insp), copArms = arms(cop)
    const agentArms = agents.map(arms)
    // whoever is speaking opens his mouth (Jenny, on Mr. Chen: "让mr chen在这里张嘴说话"); every people GLB has the 'jaw' morph
    const jawsOf = (r: Rig) => { const out: { m: SkinnedMesh; i: number }[] = []; r.model.traverse((o) => { const m = o as SkinnedMesh; const i = m.morphTargetDictionary?.jaw; if (i !== undefined) out.push({ m, i }) }); return out }
    // the crowd models' 'jaw' morph (the mouth open: people_lib capture_jaw), for the shout
    const agentJaws = agents.map((a) => { const out: { m: SkinnedMesh; i: number }[] = []; a.model.traverse((o) => { const m = o as SkinnedMesh; const i = m.morphTargetDictionary?.jaw; if (i !== undefined) out.push({ m, i }) }); return out })
    return { point: pointingHand(rowe.model), lift, copBundle, copBook, lane, thrown, boy, cart2, lift2, woman, roweBundle, roweBook, bookTex: notebookTexture(), insp, inspArms, copArms, agentArms, agentJaws, talkers: [] as { rig: Rig; who: string; jaws: { m: SkinnedMesh; i: number }[]; v: number }[], jawsOf, lineArms, roweArms, rowe, mrChen, wu, line, cart, pelvis: pelvis as Bone | null, wheels, seat, wheelR, cop, agents, circles, bodies: [] as { x: number; z: number }[], axle: new Vector3(), heading: new Vector3(1, 0, 0), angle: 0, last: new Vector3() }
  }, [by])

  useEffect(() => {
    if (import.meta.env.DEV) (window as unknown as Record<string, unknown>).__crowd = sim
    const g = group.current!
    g.add(sim.lane, sim.cart.root, sim.cart2.root, sim.woman.root, sim.insp.root, sim.cop.root, sim.rowe.root, sim.mrChen.root, sim.wu.root, ...sim.line.map((r) => r.root))
    // the rifle in your own hands (Bhag Singh): a child of the camera, so it moves with your look
    const rifle = fpRifle.current // the ref is detached by the time the cleanup runs
    const hand = fpHand.current, book = fpBook.current, held = fpBundle.current
    scene.add(camera)
    if (rifle) camera.add(rifle)
    if (hand) camera.add(hand)
    if (book) camera.add(book)
    if (held) camera.add(held)
    // rifles (one instanced draw call): butt by the right foot, muzzle at the shoulder
    if (rifles.current) {
      const m = new Matrix4()
      LINE.forEach((l, i) => { m.makeTranslation(l.x - 0.2, 0.12 + 0.62, l.z + 0.2); if (story.as === 'bhag' && i === BHAG_SPOT) m.makeScale(0, 0, 0); rifles.current!.setMatrixAt(i, m) })
      rifles.current.instanceMatrix.needsUpdate = true
    }
    // what is left on the road afterwards (one instanced call for the leaflets)
    if (leaflets.current) {
      const R2 = rng(530), m = new Matrix4(), q = new Quaternion(), s = new Vector3(1, 1, 1), p = new Vector3()
      for (let i = 0; i < LEAFLETS; i++) {
        p.set(R2.range(-21, -11), 0.005 + (i % 7) * 0.0007, R2.range(-7.2, -2.2)); if (Math.abs(p.z) > 5) p.y += 0.12
        q.setFromEuler(new Euler(-Math.PI / 2, 0, R2.range(0, Math.PI * 2)))
        leaflets.current.setMatrixAt(i, m.compose(p, q, s))
      }
      leaflets.current.instanceMatrix.needsUpdate = true
    }
    for (const a of sim.agents) g.add(a.root)
    return () => {
      g.clear(); crowd.circles = []; crowd.boxes = []; story.solids = []
      if (rifle) camera.remove(rifle)
      if (hand) camera.remove(hand)
      if (book) camera.remove(book)
      if (held) camera.remove(held)
      scene.remove(camera)
      for (const r of [sim.cart, sim.cart2, sim.woman, sim.boy, sim.insp, sim.cop, sim.rowe, sim.mrChen, sim.wu, ...sim.line, ...sim.agents]) {
        r.mixer.stopAllAction()
        r.model.traverse((o) => { const m = o as SkinnedMesh; if (m.isSkinnedMesh) m.skeleton.dispose() }) // bone textures
      }
    }
  }, [sim])

  const wuNod = useRef(0) // seconds since Mr. Wu began to nod at the handbill
  const fired = useRef({ heldW: 0, openAt: -1, lineKey: '', lineAt: 0, womanAt: -1, womanGo: -1, handW: 0, bookW: 0, heckler: -1, heckleAt: -99, fetchers: null as null | Agent[], fetchAt: 0, pullAt: -1, copPlaced: false, copAtSeat: false, frontGo: -1, inspUp: 0, inspDown: 0, waveAt: -1, waveKey: '', nodAt: -1, nodKey: '', chantAt: -99, roweSay: 0, roweArm: 0, gesture: 0, shots: [] as number[], metAt: -1, escPts: null as null | { x: number; z: number }[], turned: false, escape: false, stage: '', cues: 0, places: 0, lastCue: -99, lastLen: 5.8, lastVoice: 0, clock: 0, choice: false, after: false, volley: false, crowdOn: false, copOn: false, npcAt: false, npcGo: false, pose: 0, caneSwing: 0 })
  const tmp = useMemo(() => ({ v: new Vector3(), h: new Vector3(), d: new Vector3(), e: new Vector3(), p: new Vector3(), s: new Vector3(1, 1, 1), m: new Matrix4(), q: new Quaternion() }), [])
  // Lyle's morning, the two places his walk passes (Jenny: show them): the constable at the corner searching a stopped
  // rickshaw (he glances at you when the line comes), then that rickshaw's puller trotting alongside you, touting
  const lyWalk = useRef({ done: [] as boolean[], phase: 'search' as 'search' | 'tout' | 'drop', lineAt: -99, glanceAt: -99, speakAt: -99, shakeAt: -99, studentAt: -99, alongside: false, copArms: null as null | Record<string, Object3D | undefined>, tv: new Vector3() })
  const mcStep = useRef({ on: false }) // Mr. Chen is stepping to his place (hysteresis: he does not shuffle at every step of yours)
  const mcBend = useRef({ w: 0, arms: null as null | Record<string, Object3D | undefined> }) // Mr. Chen stooping over his brother (Lyle's afternoon)

  useFrame((_, rawDt) => {
    sim.point.restore()
    const dt = Math.min(rawDt, 0.05)
    const f = fired.current
    if (f.stage !== story.stage) { f.stage = story.stage; f.cues = 0; f.choice = false; f.after = false; f.volley = false; story.t = 0 }
    if (!story.paused) { story.t += dt; f.clock += dt }
    const st = story.stage, t = story.t
    const aftermath = (st === 'volley' && t > 3) || st === 'after' || st === 'photo'
    if (plinth.current) plinth.current.visible = st === 'volley' || st === 'after' || st === 'photo'
    if (leaflets.current) leaflets.current.visible = aftermath
    if (litter.current) litter.current.visible = aftermath

    // ---------- the cart
    const cart = sim.cart
    // Zhou's day: from the first frame you are between your own shafts (Jenny: not a rickshaw left at the kerb); Chen Liang climbs in behind you
    const pulling = st === 'pull' || st === 'checkpoint' || story.escape || (story.as === 'zhou' && st === 'morning')
    if (story.escape && !f.escape) { f.escape = true; sim.last.set(0, 0, 0) } // fresh hitch: the cart trails behind you from here
    const parked = story.as === 'zhou' && (st === 'afternoon' || st === 'gate' || st === 'volley' || (st === 'after' && !story.escape))
    const npc = st === 'post' && t > POST_RICKSHAW_AT // Bhag's morning: Zhou's rickshaw, pulled by Zhou
    const lyleWalk = story.as === 'lyle' && st === 'stroll' // Lyle's morning: a rickshaw searched at the corner, then touting for him
    cart.root.visible = pulling || parked || npc || lyleWalk
    kerb.on = false
    story.cart.on = pulling
    if (pulling) {
      const hitch = tmp.v.set(fp.pos.x, 0, fp.pos.z)
      if (hitch.distanceTo(sim.last) > 1.5) sim.last.set(0, 0, 0) // you were moved under a fade (the pull east): the cart comes with you, behind you
      if (sim.last.lengthSq() === 0) { sim.heading.set(-Math.sin(fp.yaw), 0, -Math.cos(fp.yaw)); sim.axle.copy(hitch).addScaledVector(sim.heading, -TRAIL); sim.last.copy(hitch) }
      const moved = hitch.distanceTo(sim.last) * Math.sign(tmp.h.subVectors(hitch, sim.last).dot(sim.heading) || 1) // backing up turns the wheels back
      const h = tmp.h.copy(hitch).sub(sim.axle)
      if (h.lengthSq() > 1e-6) sim.heading.copy(h.normalize())
      sim.axle.copy(hitch).addScaledVector(sim.heading, -TRAIL)
      sim.angle += moved / sim.wheelR
      sim.last.copy(hitch)
      cart.root.position.copy(hitch)
      cart.root.rotation.y = Math.atan2(sim.heading.x, sim.heading.z)
      play(cart, fp.moving > 0.25 ? 'PullWalk' : 'PullIdle', 0.25, Math.max(0.5, fp.moving / (Number(cart.data.pullwalk_speed) || 1.25)))
    } else if (npc) {
      const v = Number(cart.data.pullwalk_speed) || 1.5
      const rel = story.release // waved on (or the name taken): it pulls away east, and is gone up the road
      const x = rel !== null ? NPC_CART.to + v * Math.max(0, t - rel - 0.6) : Math.min(NPC_CART.to, NPC_CART.from + v * (t - POST_RICKSHAW_AT))
      if (x > 44) cart.root.visible = false
      sim.angle += (x - cart.root.position.x > 0 && cart.root.position.x > 0 ? x - cart.root.position.x : 0) / sim.wheelR
      cart.root.position.set(x, 0, NPC_CART.z)
      cart.root.rotation.y = Math.PI / 2
      const moving = rel !== null ? t - rel > 0.6 : x < NPC_CART.to
      play(cart, moving ? 'PullWalk' : 'PullIdle', 0.3, 1)
      if (!f.npcGo) { f.npcGo = true; chen.state = 'ride' } // once: after the noon beat he gets down
      if (!moving && !f.npcAt) { f.npcAt = true; ev.current({ kind: 'checkpoint' }) }
    } else if (lyleWalk) {
      const lw = lyWalk.current
      if (lw.phase === 'search') { // the corner, in step with its line (Jenny: the cushion went up before the narrator said so):
        // before the line he stands at the kerb and there is no rickshaw; with it one pulls up in the near lane (1.6 s), he lifts
        // its cushion, straightens to look at you on "He glances at your hat", and turns back to it
        const since = lw.lineAt > 0 ? f.clock - lw.lineAt : -1
        const arrive = since < 0 ? 0 : Math.min(1, since / 1.6)
        cart.root.visible = since >= 0
        cart.root.position.set(LYLE_SEARCH.x + (1 - ease(arrive)) * 6, 0, LYLE_SEARCH.z)
        cart.root.rotation.y = -Math.PI / 2
        play(cart, arrive < 1 ? 'PullWalk' : 'PullIdle', 0.3, 1)
        const g = f.clock - lw.glanceAt, c = (since - 2.0) % 6.5
        sim.lift.angle = since < 2.0 || (g >= -0.4 && g < 2.6) ? Math.max(0, sim.lift.angle - dt * 2.5) : c < 3 ? 0.85 * ease(c / 0.7) : Math.max(0, 0.85 * (1 - (c - 3) / 0.5))
        if (lw.glanceAt > 0 && g > 2.8 && fp.pos.x < LYLE_SEARCH.x - 0.5) lw.phase = 'tout' // he waves it on; its puller comes after you
      } else { // trotting a pace to your left, in the road beside the kerb; then he lets you go and stops
        // a little ahead of you on your right as you walk west, where you can see him without turning ("without looking")
        const tx = fp.pos.x - 1.6, tz = Math.min(fp.pos.z - 1.35, 4.5) // in the road, clear of the kerb's telegraph poles (z 5.45)
        const at = cart.root.position, dx = tx - at.x, dz = tz - at.z, d = Math.hypot(dx, dz)
        const v = lw.phase === 'drop' ? 0 : Math.min(3.4, 0.6 + d * 1.6)
        lw.alongside = lw.phase === 'tout' && d < 0.7
        const step = Math.min(d, v * dt)
        if (d > 1e-3 && step > 0) { at.x += (dx / d) * step; at.z += (dz / d) * step }
        sim.angle += step / sim.wheelR
        const yaw = d > 0.3 && v > 0 ? Math.atan2(dx, dz) : -Math.PI / 2 // alongside, he faces the way you walk (west)
        cart.root.rotation.y += Math.atan2(Math.sin(yaw - cart.root.rotation.y), Math.cos(yaw - cart.root.rotation.y)) * Math.min(1, dt * 3)
        const sp = step / Math.max(dt, 1e-3)
        play(cart, sp > 0.2 ? 'PullWalk' : 'PullIdle', 0.3, Math.max(0.6, sp / (Number(cart.data.pullwalk_speed) || 1.25)))
        sim.lift.angle = 0
      }
    } else if (parked) {
      const at = PARK
      cart.root.position.set(at.x, 0, at.z)
      cart.root.rotation.set(0, at.yaw, story.tipped ? 1.32 : 0, 'YXZ') // "your rickshaw is on its side": rolled over onto one wheel
      if (story.tipped) cart.root.position.y = 0.45
      play(cart, 'PullIdle', 0)
      sim.last.set(0, 0, 0)
    }
    if (cart.root.visible) {
      cart.mixer.update(dt)
      if (sim.pelvis) sim.pelvis.scale.setScalar(npc || lyleWalk ? 1 : 1e-4) // the puller shows only when it's someone else (Bhag's morning); folded when you pull or have left the cart
      for (const w of sim.wheels) w.bone.quaternion.copy(w.rest).multiply(tmp.q.setFromAxisAngle(w.axis, sim.angle))
      cart.root.updateMatrixWorld(true)
      story.cart.seat.copy(sim.seat).applyMatrix4(cart.root.matrixWorld)
      story.cart.seatYaw = cart.root.rotation.y
      lod(cart, cart.root.position.distanceTo(camera.position))
    }

    // ---------- Zhou's noon: the rickshaw stopped at the corner in front of yours, its cushion up and down under the constable's
    // hand ("has stopped the rickshaw in front of yours. He lifts its seat cushion"); once he turns to you, it goes on east
    const zhouNoon = story.as === 'zhou' && (st === 'pull' || st === 'checkpoint') && !story.escape
    const searchFront = st === 'pull' || (st === 'checkpoint' && f.frontGo < 0 && (story.beat === '' || story.beat === 'noon.approach')) // until you choose (the beat comes a frame after the stage)
    {
      const front = sim.cart2, l2 = sim.lift2
      if (!zhouNoon) f.frontGo = -1
      else if (!searchFront && f.frontGo < 0) f.frontGo = f.clock
      const went = f.frontGo >= 0 ? Math.max(0, f.clock - f.frontGo - 0.6) : 0
      const fx = FRONT.x + went * 1.5
      front.root.visible = zhouNoon && fx < 44
      if (front.root.visible) {
        front.root.position.set(fx, 0, FRONT.z); front.root.rotation.y = Math.PI / 2
        play(front, went > 0 ? 'PullWalk' : 'PullIdle', 0.3, 1)
        front.mixer.update(dt)
        const c = f.clock % 6.5
        l2.angle = searchFront ? (c < 3 ? 0.85 * ease(c / 0.7) : Math.max(0, 0.85 * (1 - (c - 3) / 0.5))) : Math.max(0, l2.angle - dt * 2.2)
        l2.hinge.rotation.z = -l2.angle; l2.root.visible = l2.angle > 0.01; l2.bundle.visible = false; l2.sheets.visible = false; l2.towel.visible = false
        front.root.updateMatrixWorld(true)
        lod(front, front.root.position.distanceTo(camera.position))
      }
    }
    // ---------- Bhag's morning, the first rickshaw: "An old woman with a basket of eggs. Under her cushion, a towel. You wave her
    // on. Across the road the sergeant nods." It pulls up at your corner before the line; with the line you step to it, lift the
    // corner of her cushion, let it fall and wave her on, and it goes on east
    const bhagPost = story.as === 'bhag' && st === 'post'
    if (!bhagPost) { f.womanAt = -1; f.womanGo = -1 }
    sim.woman.root.visible = false
    if (bhagPost) {
      const front = sim.cart2, l2 = sim.lift2, w = f.womanAt >= 0 ? f.clock - f.womanAt : -1
      if (w > 3.4 && f.womanGo < 0) f.womanGo = f.clock
      const x = f.womanGo >= 0 ? NPC_CART.to + 1.5 * (f.clock - f.womanGo) : Math.min(NPC_CART.to, 8 + 1.5 * Math.max(0, t - 1.5))
      front.root.visible = sim.woman.root.visible = x < 44
      if (front.root.visible) {
        front.root.position.set(x, 0, NPC_CART.z); front.root.rotation.y = Math.PI / 2
        play(front, x < NPC_CART.to || f.womanGo >= 0 ? 'PullWalk' : 'PullIdle', 0.3, 1)
        front.mixer.update(dt); front.root.updateMatrixWorld(true)
        const open = w > 0.5 && w < 2.4
        l2.angle = open ? Math.min(0.85, l2.angle + dt * 1.6) : Math.max(0, l2.angle - dt * 2.2)
        l2.hinge.rotation.z = -l2.angle; l2.root.visible = l2.angle > 0.01; l2.bundle.visible = false; l2.sheets.visible = false; l2.towel.visible = true
        sim.woman.root.position.copy(sim.seat).applyMatrix4(front.root.matrixWorld); sim.woman.root.rotation.y = Math.PI / 2
        sim.woman.mixer.update(dt)
        // her hips on the cushion, whatever the borrowed Sit clip does (she floated above it: Jenny): as Chen Liang's in 'ride',
        // the pelvis 0.26 m over the seat point (the cushion top + 9 cm)
        const wp = sim.woman.model.getObjectByName('pelvis')
        if (wp) {
          const seatY = sim.woman.root.position.y
          sim.woman.root.updateMatrixWorld(true)
          sim.woman.root.position.y += seatY + 0.26 - wp.getWorldPosition(tmp.p).y
        }
        lod(front, front.root.position.distanceTo(camera.position)); lod(sim.woman, sim.woman.root.position.distanceTo(camera.position))
        if (w >= 0 && w < 3.8 && !story.paused) { // you step to her seat, look at the cushion as it comes up, then at her puller as you wave him on
          if (w < 2.6) { const stand = tmp.p.set(-0.95, 0, -1.2).applyMatrix4(front.root.matrixWorld); fp.pos.x += (stand.x - fp.pos.x) * Math.min(1, dt * 2.5); fp.pos.z += (stand.z - fp.pos.z) * Math.min(1, dt * 2.5) }
          const look = w < 2.4 ? tmp.e.set(-0.27, 0.86, -1.46).applyMatrix4(front.root.matrixWorld) : tmp.e.copy(front.root.position).setY(1.4)
          const lx = look.x - fp.pos.x, lz = look.z - fp.pos.z, ly = look.y - (fp.pos.y + fp.eye), k = Math.min(1, dt * 2.5)
          fp.yaw += Math.atan2(Math.sin(Math.atan2(-lx, -lz) - fp.yaw), Math.cos(Math.atan2(-lx, -lz) - fp.yaw)) * k
          fp.pitch += (Math.atan2(ly, Math.hypot(lx, lz)) - fp.pitch) * k
        }
      }
    }

    // the line on screen at Zhou's noon, and how long it has been up (the constable's search of your own seat follows it)
    const zb = zhouNoon ? story.beat : '', zl = story.line
    if (zb + zl !== f.waveKey) { f.waveKey = zb + zl; f.waveAt = f.clock }
    const zSince = f.clock - f.waveAt
    // the lane: back at the corner (after the throw) he comes to your seat, lifts the cushion (nothing), lets it fall, waves you on
    if (!(zb === 'noon.lane' && zl === 2)) f.openAt = -1
    else if (f.copAtSeat && f.openAt < 0) f.openAt = f.clock
    const zOpen = (zb === 'noon.hide' && zl === 2) || (zb === 'noon.lane' && zl === 2 && f.openAt >= 0 && f.clock - f.openAt < 2.2) // "He lifts the corner of the cushion"
    const zWave = zb === 'noon.hide' && zl === 3 ? zSince : zb === 'noon.lane' && zl === 2 && f.openAt >= 0 ? f.clock - f.openAt - 2.2 : -1 // "and waves you on"
    // the lane set: the bundle thrown behind the baskets, the boy reading the sheets
    sim.lane.visible = zb === 'noon.lane'
    if (sim.lane.visible) {
      const u = zl === 2 ? (zSince - 0.15) / 0.6 : zl > 2 ? 1 : -1
      sim.thrown.visible = u >= 0
      if (u >= 0) {
        const e = Math.min(1, u), sx = fp.pos.x - Math.sin(fp.yaw) * 0.45, sz = fp.pos.z - Math.cos(fp.yaw) * 0.45, ex = LANE.x - 0.6, ez = -8.3
        sim.thrown.position.set(sx + (ex - sx) * e, 1.15 + (0.16 - 1.15) * e + 0.7 * Math.sin(Math.PI * e), sz + (ez - sz) * e)
        sim.thrown.rotation.set(e * 5, e * 2, 0)
        if (e >= 1) sim.thrown.rotation.set(0, 0.6, 0)
      }
      sim.boy.root.visible = zl >= 3
      if (sim.boy.root.visible) { sim.boy.mixer.update(dt); lod(sim.boy, sim.boy.root.position.distanceTo(camera.position)) }
    }

    // ---------- Zhou's hire: you turn and watch him climb into your rickshaw behind you, and keep him in view while he talks from the seat
    if (story.as === 'zhou' && ((st === 'morning' && (chen.state === 'board' || chen.state === 'ride')) || (story.escape && chen.state === 'board'))) { // and after the shooting, while he climbs in (seated, the run turns you east)
      const tx = chen.pos.x - fp.pos.x, tz = chen.pos.z - fp.pos.z
      const ty = chen.pos.y + (chen.state === 'ride' ? 0.8 : 1.2) - (fp.pos.y + fp.eye)
      const yw = Math.atan2(-tx, -tz), pt = Math.max(-0.5, Math.atan2(ty, Math.hypot(tx, tz)))
      const k = Math.min(1, dt * 3.5)
      fp.yaw += Math.atan2(Math.sin(yw - fp.yaw), Math.cos(yw - fp.yaw)) * k
      fp.pitch += (pt - fp.pitch) * k
    }

    // ---------- Bhag at the corner: you step to the side of the stopped rickshaw and lift the cushion (story.bhag.lift)
    const L = story.bhag.lift, lift = sim.lift
    if (L && npc) {
      lift.root.scale.x = 1
      if (!story.paused) L.t += dt
      const open = L.kind === 'corner' ? 0.85 : L.kind === 'up' ? 1.3 : 0
      lift.angle = open ? open * ease(L.t / 0.7) : Math.max(0, lift.angle - dt * 2.2) // up over 0.7 s; let fall a little faster
      lift.hinge.rotation.z = -lift.angle // the outer edge comes up
      lift.root.visible = lift.angle > 0.01
      lift.bundle.visible = L.kind === 'up'
      lift.sheets.visible = L.kind !== 'taken'
      // where you stand: beside the seat on your side of the cart; you look at the corner, then up at him
      cart.root.updateMatrixWorld(true)
      const stand = tmp.p.set(-0.95, 0, -1.2).applyMatrix4(cart.root.matrixWorld)
      if (story.release === null) { fp.pos.x += (stand.x - fp.pos.x) * Math.min(1, dt * 2.5); fp.pos.z += (stand.z - fp.pos.z) * Math.min(1, dt * 2.5) }
      const look = chen.state === 'alight' || chen.state === 'leave' ? tmp.e.set(chen.pos.x, chen.pos.y + 1.35, chen.pos.z) // he gets down and walks off
        : story.release !== null ? tmp.e.copy(cart.root.position).setY(1.2) // it goes on up the road
        : L.kind === 'corner' || L.kind === 'up'
        ? (L.t < 1.9 ? tmp.e.set(-0.27, 0.86, -1.46).applyMatrix4(cart.root.matrixWorld) : tmp.e.set(chen.pos.x, chen.pos.y + 0.78, chen.pos.z))
        : tmp.e.set(ROWE.x, 1.5, ROWE.z) // let fall / taken: your eyes go across the road to the sergeant
      const lx = look.x - fp.pos.x, lz = look.z - fp.pos.z, ly = look.y - (fp.pos.y + fp.eye)
      const k = Math.min(1, dt * (L.t < 0.4 ? 2 : 3.2))
      fp.yaw += Math.atan2(Math.sin(Math.atan2(-lx, -lz) - fp.yaw), Math.cos(Math.atan2(-lx, -lz) - fp.yaw)) * k
      fp.pitch += (Math.atan2(ly, Math.hypot(lx, lz)) - fp.pitch) * k
    } else if (zb === 'noon.hide' || zb === 'noon.lane') { // Zhou's noon: the constable lifts the corner of your own cushion
      // (printed paper under it; nothing, if you threw the bundle away in the lane), and lets it fall
      lift.root.scale.x = 1
      lift.angle = zOpen && f.copAtSeat ? Math.min(0.85, lift.angle + dt * 1.6) : Math.max(0, lift.angle - dt * 2.2)
      lift.hinge.rotation.z = -lift.angle; lift.root.visible = lift.angle > 0.01
      lift.bundle.visible = false; lift.sheets.visible = zb === 'noon.hide' || (zb === 'noon.lane' && zl < 2); lift.towel.visible = false
    } else if (story.as === 'zhou' && chen.state === 'ride' && !story.escape && (st === 'morning' || st === 'pull' || st === 'checkpoint') && zb !== 'noon.hand') {
      // "sets it on the seat and sits on it. Printed sheets show at the edge": the corner of the stack past the cushion
      lift.root.scale.x = 1; lift.angle = 0; lift.hinge.rotation.z = 0; lift.root.visible = true
      lift.bundle.visible = false; lift.sheets.visible = true; lift.towel.visible = false
    } else if (lyleWalk) { // the cushion of the rickshaw searched at the corner (nothing under it), lifted on the kerb side
      lift.root.scale.x = -1
      lift.hinge.rotation.z = -lift.angle; lift.root.visible = lift.angle > 0.01; lift.bundle.visible = false; lift.sheets.visible = false
    } else if (lift.root.visible) { lift.angle = 0; lift.root.visible = false }

    if (zb && zb !== 'noon.approach') {
      cart.root.updateMatrixWorld(true)
      const cp = sim.cop.root.position
      const look = zb === 'noon.lane' && (zl < 2 || (zl === 2 && zSince < 1.6)) ? tmp.e.set(LANE.x - 0.8, 0.6, -8.0) // the lane, the baskets
        : zb === 'noon.lane' && zl === 3 && (chen.state === 'gone' || zSince > 3.2) ? tmp.e.set(LANE.x - 1.6, 0.6, -7.7) // "Behind you in the lane, a boy"
        : lift.angle > 0.05 ? tmp.e.set(-0.27, 0.86, -1.46).applyMatrix4(cart.root.matrixWorld)
        : chen.state === 'alight' || chen.state === 'leave' || chen.state === 'board' ? tmp.e.set(chen.pos.x, chen.pos.y + 1.3, chen.pos.z)
        : tmp.e.set(cp.x, 1.55, cp.z)
      const lx = look.x - fp.pos.x, lz = look.z - fp.pos.z, ly = look.y - (fp.pos.y + fp.eye), k = Math.min(1, dt * 2.5)
      fp.yaw += Math.atan2(Math.sin(Math.atan2(-lx, -lz) - fp.yaw), Math.cos(Math.atan2(-lx, -lz) - fp.yaw)) * k
      fp.pitch += (Math.max(-0.6, Math.atan2(ly, Math.hypot(lx, lz))) - fp.pitch) * k
    }

    // ---------- the constable at the corner
    const lyle = story.as === 'lyle'
    const lyleGate = lyle && (st === 'afternoon' || st === 'gate' || st === 'volley' || st === 'after')
    sim.rowe.root.visible = st === 'post' || lyleGate || zhouNoon // Zhou's noon: "his British sergeant, who is watching the traffic and not you"
    if (lyleGate) { // Lyle's day: the sergeant by the east pier; once you are behind the line, beside you
      const esc = story.lyle.escort
      let want: number
      if (esc) { // "He walks you through the gate himself": he leads a pace ahead along ESCORT, you follow (lockMove holds the keys).
        // After the firing (esc.out) he walks you out again: through the line and along the station front past the east pier,
        // where Chen Liang sits with Mr. Chen, and you keep them in view as you pass (Jenny: "Edward can't see Chen Liang")
        // round Chen Liang too (where he stands and where he is going, by the gate): you and the sergeant walked through him (Jenny)
        const chenObs: Obstacle[] = chen.state === 'gone' ? [] : esc.out ? [{ x: chen.pos.x, z: chen.pos.z, r: 0.7 }] : [{ x: chen.pos.x, z: chen.pos.z, r: 0.75, road: true }, { x: GATE.x + 2.2, z: GATE.z + 1.3, r: 0.75, road: true }]
        if (!f.escPts) f.escPts = aroundPoles(esc.out ? walkOut(fp.pos.x, fp.pos.z, sim.bodies) : [{ x: fp.pos.x, z: fp.pos.z }, ...ESCORT], chenObs)
        const pts = f.escPts
        let total = 0
        for (let k = 1; k < pts.length; k++) total += Math.hypot(pts[k].x - pts[k - 1].x, pts[k].z - pts[k - 1].z)
        const at = (s: number) => { // a point s metres along the path
          for (let k = 1; k < pts.length; k++) {
            const a = pts[k - 1], b2 = pts[k], L = Math.hypot(b2.x - a.x, b2.z - a.z)
            if (s <= L || k === pts.length - 1) { const u = Math.min(1, s / Math.max(L, 1e-6)); return { x: a.x + (b2.x - a.x) * u, z: a.z + (b2.z - a.z) * u } }
            s -= L
          }
          return { ...pts[pts.length - 1] }
        }
        // going in, you end where he put you; going out, you stop a pace behind him at the end of the path
        const mine = esc.out ? total - 1.1 : total
        if (!esc.done) esc.s = Math.min(mine, esc.s + 1.15 * dt)
        // going in, the last stretch: he steps aside to his place beside you, and you turn round to the street before you get
        // there (you walked on into his back, and only turned once you had stopped: Jenny)
        const last = !esc.out && total - esc.s < 1.6
        const me = at(esc.s), ahead = last ? tmp.h.set(ROWE_BEHIND.x, 0, ROWE_BEHIND.z) : at(Math.min(total, esc.s + 1.1))
        const hx = me.x - fp.pos.x, hz = me.z - fp.pos.z
        fp.pos.x = me.x; fp.pos.z = me.z; fp.moving = Math.hypot(hx, hz) / Math.max(dt, 1e-3)
        let yw = last ? Math.PI : Math.hypot(hx, hz) > 1e-4 ? Math.atan2(-hx, -hz) : fp.yaw, pt = fp.pitch
        if (esc.out && me.x > GATE.x + 0.6) { // out in front of the line: your eyes go to the two of them by the pier
          const lx = GATEPOST.x + 0.3 - me.x, lz = GATEPOST.z + 0.2 - me.z
          yw = Math.atan2(-lx, -lz); pt = Math.atan2(0.75 - fp.eye, Math.hypot(lx, lz))
        }
        fp.yaw += Math.atan2(Math.sin(yw - fp.yaw), Math.cos(yw - fp.yaw)) * Math.min(1, dt * 3)
        fp.pitch += (pt - fp.pitch) * Math.min(1, dt * 2)
        const rp = sim.rowe.root.position, dx = ahead.x - rp.x, dz = ahead.z - rp.z
        const gapTo = Math.hypot(dx, dz), stepped = Math.min(gapTo, 2.2 * dt) // from where he stood, he walks onto the path (no jump)
        if (gapTo > 1e-6) { rp.x += (dx / gapTo) * stepped; rp.z += (dz / gapTo) * stepped; pushOffPoles(rp) }
        if (chen.state !== 'gone') { const cx = rp.x - chen.pos.x, cz = rp.z - chen.pos.z, cd = Math.hypot(cx, cz); if (cd < 0.55 && cd > 1e-4) { rp.x = chen.pos.x + (cx / cd) * 0.55; rp.z = chen.pos.z + (cz / cd) * 0.55 } } // not through him
        rp.y = 0.12
        want = stepped > 1e-4 ? Math.atan2(dx, dz) : sim.rowe.root.rotation.y
        if (stepped / Math.max(dt, 1e-3) > 0.3) play(sim.rowe, 'Walk', 0.25, 1.15 / (Number(sim.rowe.data.walk_speed) || 1.1))
        else play(sim.rowe, 'Watch', 0.4, 1)
        if (esc.s >= mine - 1e-3) {
          if (esc.out) { esc.done = true; fp.moving = 0 } // you stand there until the scene ends (the fade to the evening)
          else { story.lyle.escort = null; story.lyle.behind = true; fp.pos.set(BEHIND_LINE.x, 0, BEHIND_LINE.z); fp.moving = 0; f.escPts = null }
        }
      } else {
        const at = story.lyle.behind ? ROWE_BEHIND : ROWE_GATE
        const rp = sim.rowe.root.position
        if (story.lyle.behind && Math.hypot(rp.x - at.x, rp.z - at.z) > 0.05) { // steps aside to his place beside you
          const dx = at.x - rp.x, dz = at.z - rp.z, d = Math.hypot(dx, dz), v = Math.min(d, 1.1 * dt)
          rp.x += (dx / d) * v; rp.z += (dz / d) * v; want = Math.atan2(dx, dz); play(sim.rowe, 'Walk', 0.25, 1)
        } else { rp.set(at.x, 0.12, at.z); want = story.lyle.behind ? Math.PI : Math.atan2(fp.pos.x - at.x, fp.pos.z - at.z); play(sim.rowe, 'Watch', 0.35, 1) }
        if (story.lyle.behind) { fp.yaw += Math.atan2(Math.sin(Math.PI - fp.yaw), Math.cos(Math.PI - fp.yaw)) * Math.min(1, dt * 1.5) * (f.turned ? 0 : 1); if (Math.abs(Math.sin((fp.yaw - Math.PI) / 2)) < 0.02) f.turned = true }
      }
      sim.rowe.root.rotation.y += Math.atan2(Math.sin(want - sim.rowe.root.rotation.y), Math.cos(want - sim.rowe.root.rotation.y)) * Math.min(1, dt * 2)
      sim.rowe.mixer.update(dt)
      // "Not you. Back.": his hand comes up toward Mr. Chen, palm out, and stays while the two lines are read
      // held until you answer him (the gate beat's choice), then lowered
      const up = f.metAt >= 0 && !story.lyle.behind && !esc && !story.lyle.ask && t - f.metAt > 0.15 ? 1 : 0
      f.gesture += (up - f.gesture) * Math.min(1, dt * 4)
      const g = ease(f.gesture)
      if (g > 0) {
        sim.rowe.root.updateMatrixWorld(true)
        const mc = sim.mrChen.root.position, rp = sim.rowe.root.position
        tmp.v.set(mc.x - rp.x, 0, mc.z - rp.z).normalize()
        aimBone(sim.roweArms.upperarm_r, tmp.h.copy(tmp.v).multiplyScalar(0.92).add(_up.set(0, 0.22, 0)).normalize(), g)
        aimBone(sim.roweArms.lowerarm_r, tmp.h.copy(tmp.v).multiplyScalar(0.3).add(_up.set(0, 0.95, 0)).normalize(), g)
      }
      lod(sim.rowe, sim.rowe.root.position.distanceTo(camera.position))
    } else if (zhouNoon) { // across the road from the constable, looking up the road at the traffic
      sim.rowe.root.position.set(ROWE.x, 0.12, ROWE.z)
      sim.rowe.root.rotation.y += Math.atan2(Math.sin(-2.4 - sim.rowe.root.rotation.y), Math.cos(-2.4 - sim.rowe.root.rotation.y)) * Math.min(1, dt * 1.5)
      play(sim.rowe, 'Watch', 0.3, 1)
      sim.rowe.mixer.update(dt)
      lod(sim.rowe, sim.rowe.root.position.distanceTo(camera.position))
    } else if (st === 'post') {
      // "Good man. Bring it here." / "The sergeant takes the bundle ... He writes the puller's licence number in his own notebook":
      // he comes across the road to the rickshaw, the bundle goes into his left hand and his notebook comes out in his right
      const rp = sim.rowe.root.position
      const comes = story.beat === 'bhag.search' && story.line >= 2
      cart.root.updateMatrixWorld(true)
      const goal = comes ? tmp.p.set(-1.0, 0, -2.6).applyMatrix4(cart.root.matrixWorld) : tmp.p.set(ROWE.x, 0, ROWE.z)
      const gdx = goal.x - rp.x, gdz = goal.z - rp.z, gd = Math.hypot(gdx, gdz), walking = gd > 0.08
      if (walking) { const s2 = Math.min(gd, 1.5 * dt); rp.x += (gdx / gd) * s2; rp.z += (gdz / gd) * s2; pushOffPoles(rp) }
      rp.y = Math.abs(rp.z) > 5 ? 0.12 : 0
      play(sim.rowe, walking ? 'Walk' : 'Watch', 0.3, 1)
      const has = comes && !walking
      sim.roweBundle.visible = sim.roweBook.visible = has
      // "Across the road the sergeant is looking the other way": while you let the cushion fall and wave them on, he faces west
      const away = story.beat === 'bhag.wave' && story.line >= 1
      const seatP = tmp.d.set(-0.27, 0.86, -1.46).applyMatrix4(cart.root.matrixWorld)
      const want = walking ? Math.atan2(gdx, gdz) : away ? -Math.PI / 2 : has ? Math.atan2(seatP.x - rp.x, seatP.z - rp.z) : Math.atan2(fp.pos.x - rp.x, fp.pos.z - rp.z)
      sim.rowe.root.rotation.y += Math.atan2(Math.sin(want - sim.rowe.root.rotation.y), Math.cos(want - sim.rowe.root.rotation.y)) * Math.min(1, dt * (walking ? 4 : 1.5))
      sim.rowe.mixer.update(dt)
      if (has) { // the notebook up in front of his chest in the right hand, writing; the bundle held at his side in the left
        sim.rowe.root.updateMatrixWorld(true)
        const ry = sim.rowe.root.rotation.y, fw = tmp.v.set(Math.sin(ry), 0, Math.cos(ry))
        const wr = Math.sin(f.clock * 7) * 0.08
        aimBone(sim.roweArms.upperarm_r, tmp.h.copy(fw).multiplyScalar(0.35).add(_up.set(0, -0.93, 0)).normalize(), 1)
        aimBone(sim.roweArms.lowerarm_r, tmp.h.copy(fw).multiplyScalar(0.9).add(_up.set(wr, 0.35, 0)).normalize(), 1)
        aimBone(sim.roweArms.upperarm_l, tmp.h.copy(fw).multiplyScalar(0.25).add(_up.set(0, -0.97, 0)).normalize(), 1)
      }
      // a line of his: "(from across the road) Two-six-three! Every ricsha ..." he calls to you, arm up and pointing at you, then
      // sweeps it down the road to the west where the rickshaws come from; "Good man. Bring it here." beckons you, the hand curling back
      const beckon = story.beat === 'bhag.search'
      if (story.roweSays) f.roweSay += dt
      else if (f.roweArm <= 0.01) f.roweSay = 0
      const sayW = story.roweSays ? ease(f.roweSay / 0.35) * (1 - ease((f.roweSay - 4.6) / 0.6)) : 0
      f.roweArm += (sayW - f.roweArm) * Math.min(1, dt * 6)
      if (f.roweArm > 0.01) {
        sim.rowe.root.updateMatrixWorld(true)
        const toYou = tmp.v.set(fp.pos.x - rp.x, 0, fp.pos.z - rp.z).normalize()
        const west = tmp.h.set(-1, 0, 0)
        const u = beckon ? 0 : ease((f.roweSay - 1.4) / 0.8) // from you to the road
        const dir = tmp.d.copy(toYou).lerp(west, u).normalize()
        aimBone(sim.roweArms.upperarm_r, tmp.e.copy(dir).multiplyScalar(0.9).add(_up.set(0, 0.32 - 0.25 * u, 0)).normalize(), f.roweArm)
        if (beckon) { const curl = Math.max(0, Math.sin(f.roweSay * 6)); aimBone(sim.roweArms.lowerarm_r, tmp.e.copy(dir).multiplyScalar(0.9 - 0.9 * curl).add(_up.set(0, 0.25 + 0.75 * curl, 0)).normalize(), f.roweArm) }
        else { aimBone(sim.roweArms.lowerarm_r, tmp.e.copy(dir).add(_up.set(0, 0.18 - 0.12 * u, 0)).normalize(), f.roweArm); sim.point.apply(dir, f.roweArm) }
      }
      // he nods: at the old woman's rickshaw ("Across the road the sergeant nods") and at your notebook ("sees you writing, and nods")
      const nodKey = story.beat === 'bhag.name' && story.line === 3 ? 'name' : f.womanAt >= 0 && f.clock - f.womanAt > 4 ? 'woman' : ''
      if (nodKey !== f.nodKey) { f.nodKey = nodKey; f.nodAt = nodKey === 'name' ? f.clock + 3.2 : nodKey ? f.clock : -1 } // (name: after you have written it and looked up)
      const ns = f.clock - f.nodAt
      if (f.nodAt >= 0 && ns > 0 && ns < 1.6) sim.rowe.model.getObjectByName('head')?.rotateX(0.24 * Math.abs(Math.sin((Math.PI * ns) / 0.8)))
      lod(sim.rowe, sim.rowe.root.position.distanceTo(camera.position))
    }
    const cop = sim.cop
    const copOn = (pulling && !story.escape) || (lyle && st === 'stroll') // not at his corner during Zhou's escape run
    cop.root.visible = copOn
    if (copOn !== f.copOn) { f.copOn = copOn; story.solids = copOn ? [{ x: CHECKPOINT.x, z: CHECKPOINT.z, r: 0.35 }] : [] }
    if (copOn && zhouNoon) { // Zhou's noon: he searches the rickshaw in front of yours, then comes to yours
      cart.root.updateMatrixWorld(true)
      const M = searchFront ? sim.cart2.root.matrixWorld : cart.root.matrixWorld
      const goal = zb === 'noon.lane' && (zl < 2 || zSince < 1.9) ? tmp.p.set(CHECKPOINT.x, 0, CHECKPOINT.z) // (you are in the lane: he stays at his corner)
        : zb === 'noon.hand' ? tmp.p.set(fp.pos.x - Math.sin(fp.yaw) * 1.1, 0, fp.pos.z - Math.cos(fp.yaw) * 1.1) // up to you, for the bundle
        : tmp.p.set(-0.95, 0, -1.2).applyMatrix4(M).setY(0) // beside the seat on the pavement side
      const edge = tmp.e.set(-0.27, 0.86, -1.46).applyMatrix4(M) // the cushion's outer edge
      const cp = cop.root.position
      if (!f.copPlaced) { cp.copy(goal); f.copPlaced = true }
      const dx = goal.x - cp.x, dz = goal.z - cp.z, d = Math.hypot(dx, dz), stp = Math.min(d, 1.3 * dt)
      if (d > 1e-3) { cp.x += (dx / d) * stp; cp.z += (dz / d) * stp }
      const walking = d > 0.08
      f.copAtSeat = !walking && !searchFront && zb !== 'noon.hand'
      play(cop, walking ? 'Walk' : 'Watch', 0.3, 1)
      const ang = searchFront ? sim.lift2.angle : lift.angle
      const want = walking ? Math.atan2(dx, dz) : ang > 0.02 ? Math.atan2(edge.x - cp.x, edge.z - cp.z) : Math.atan2(fp.pos.x - cp.x, fp.pos.z - cp.z)
      cop.root.rotation.y += Math.atan2(Math.sin(want - cop.root.rotation.y), Math.cos(want - cop.root.rotation.y)) * Math.min(1, dt * 3)
      cop.mixer.update(dt)
      cop.root.updateMatrixWorld(true)
      const A = sim.copArms
      if (!walking && ang > 0.02) { // bent to it, his near hand on the cushion's edge
        const w = Math.min(1, ang / 0.4), ry = cop.root.rotation.y
        aimBone(cop.model.getObjectByName('spine_03') ?? undefined, tmp.d.set(Math.sin(ry) * 0.45, 0.89, Math.cos(ry) * 0.45).normalize(), w)
        const hand = tmp.h.copy(edge).setY(edge.y + 0.1 * ang)
        const side = (hand.x - cp.x) * Math.cos(ry) - (hand.z - cp.z) * Math.sin(ry) >= 0 ? 'l' : 'r'
        for (const b of [`upperarm_${side}`, `lowerarm_${side}`]) { const bone = A[b]; if (bone) aimBone(bone, tmp.v.subVectors(hand, bone.getWorldPosition(lyWalk.current.tv)).normalize(), w) }
      } else if (zWave >= 0 && zWave < 1.8) { // waves you on: the right arm up and out to the east, the hand flapping twice
        const w = Math.sin((Math.PI * zWave) / 1.8)
        aimBone(A.upperarm_r, tmp.v.set(0.85, 0.35, 0).normalize(), w)
        aimBone(A.lowerarm_r, tmp.v.set(0.7, 0.45 + 0.3 * Math.sin(zWave * 9), 0).normalize(), w)
      }
      // the hand-over: "He opens one corner and does not read it. He writes your licence number in his notebook"
      sim.copBundle.visible = zb === 'noon.hand' && zl >= 1
      sim.copBook.visible = zb === 'noon.hand' && zl === 1
      if (sim.copBundle.visible && !walking) {
        const ry = cop.root.rotation.y, fw = tmp.v.set(Math.sin(ry), 0, Math.cos(ry))
        aimBone(A.upperarm_l, tmp.h.copy(fw).multiplyScalar(0.3).add(_up.set(0, -0.95, 0)).normalize(), 1)
        if (zl === 1) {
          aimBone(A.upperarm_r, tmp.h.copy(fw).multiplyScalar(0.35).add(_up.set(0, -0.93, 0)).normalize(), 1)
          aimBone(A.lowerarm_r, tmp.h.copy(fw).multiplyScalar(0.9).add(_up.set(Math.sin(f.clock * 7) * 0.08, 0.35, 0)).normalize(), 1)
        }
      }
      story.solids = [{ x: cp.x, z: cp.z, r: 0.35 }, ...(sim.cart2.root.visible && f.frontGo < 0 ? [{ x: FRONT.x - 0.5, z: FRONT.z, r: 0.55 }, { x: FRONT.x - 1.6, z: FRONT.z, r: 0.75 }] : [])]
      lod(cop, cp.distanceTo(camera.position))
      if (st === 'pull' && fp.pos.x > CHECKPOINT.x - 3.5) { story.stage = 'checkpoint'; ev.current({ kind: 'checkpoint' }) }
    } else if (copOn) {
      f.copPlaced = false
      sim.copBundle.visible = sim.copBook.visible = false
      const lw = lyWalk.current, searching = lyle && st === 'stroll' && lw.phase === 'search'
      cart.root.updateMatrixWorld(true)
      const arrived = searching && lw.lineAt > 0 && f.clock - lw.lineAt > 1.6
      const seat = arrived ? tmp.e.set(0.27, 0.86, -1.46).applyMatrix4(cart.root.matrixWorld) : null // the cushion's outer edge (kerb side)
      if (searching) cop.root.position.set(LYLE_COP.x, 0, LYLE_COP.z) // at the kerb, between the near lane and your pavement
      else cop.root.position.set(CHECKPOINT.x, 0, CHECKPOINT.z)
      // his head follows a puller; on Lyle's day he searches the rickshaw in front of him, and glances at you once (the line)
      const glance = lyle && f.clock - lw.glanceAt >= 0 && f.clock - lw.glanceAt < 2.6 // he straightens, looks you up and down, and turns back
      const cp = cop.root.position
      const want = glance ? Math.atan2(fp.pos.x - cp.x, fp.pos.z - cp.z) : seat ? Math.atan2(seat.x - cp.x, seat.z - cp.z) : searching ? Math.PI / 2 : lyle ? -Math.PI / 2 : Math.atan2(fp.pos.x - CHECKPOINT.x, fp.pos.z - CHECKPOINT.z)
      cop.root.rotation.y += Math.atan2(Math.sin(want - cop.root.rotation.y), Math.cos(want - cop.root.rotation.y)) * Math.min(1, dt * (glance ? 3 : 2))
      cop.mixer.update(dt)
      if (seat && sim.lift.angle > 0.02 && !glance) { // bent to it, his near hand on the cushion's edge
        lw.copArms ??= arms(cop)
        cop.root.updateMatrixWorld(true)
        const w = Math.min(1, sim.lift.angle / 0.4), ry = cop.root.rotation.y
        aimBone(cop.model.getObjectByName('spine_03') ?? undefined, tmp.d.set(Math.sin(ry) * 0.45, 0.89, Math.cos(ry) * 0.45).normalize(), w)
        const hand = tmp.h.copy(seat).setY(seat.y + 0.1 * sim.lift.angle)
        const side = (hand.x - cp.x) * Math.cos(ry) - (hand.z - cp.z) * Math.sin(ry) >= 0 ? 'l' : 'r'
        for (const b of [`upperarm_${side}`, `lowerarm_${side}`]) {
          const bone = lw.copArms[b]
          if (bone) aimBone(bone, tmp.v.subVectors(hand, bone.getWorldPosition(lw.tv)).normalize(), w)
        }
      }
      lod(cop, cop.root.position.distanceTo(camera.position))
      // (the view is yours: nothing turns it here, since you walk up to these yourself; only a small shake of the head)
      if (lyle && st === 'stroll' && !story.paused) {
        const sh = f.clock - lw.shakeAt, shake = (u: number) => (u > 0 && u < 0.8 ? 0.045 * Math.sin(u * 15) * (1 - u / 0.8) : 0)
        fp.yaw += shake(sh) - shake(sh - dt) // a small shake of the head
        chen.offering = lw.studentAt > 0 // the student offers his sheets once his line has come
      }
      // crossing the line, on either side of the road
      // close up (3.5 m short of him, on either side of the road): at 8 m, "He is searching them" came with the constable far down the road
      if (st === 'pull' && fp.pos.x > CHECKPOINT.x - 3.5) { story.stage = 'checkpoint'; ev.current({ kind: 'checkpoint' }) }
    }

    // ---------- the afternoon
    const afternoon = st === 'afternoon' || st === 'gate' || st === 'volley' || st === 'after'
    if (afternoon !== f.crowdOn) {
      f.crowdOn = afternoon
      crowd.circles = afternoon ? sim.circles : []
      crowd.boxes = []
      if (afternoon) murmur(0.8, 3)
      else murmur(0, 0.5)
    }
    const bhag = story.as === 'bhag'
    const cues = st === 'post' ? POST_CUES : st === 'stroll' ? STROLL_CUES
      : st === 'afternoon' ? (bhag ? LINE_CUES : lyle ? LYLE_CUES : AFTERNOON_CUES) : st === 'gate' ? (bhag ? LINE_GATE_CUES : lyle ? LYLE_GATE_CUES : GATE_CUES) : []
    const emit = (cue: Cue) => { f.lastCue = f.clock; f.lastVoice = cue.sfx === 'chant' ? 7.4 : voiceSeconds(cue.who, cue.text); /* the chant clip runs 7.4 s: the next line waits for it */ f.lastLen = Math.max(5.8, f.lastVoice + 0.8); if (cue.sfx === 'chant') f.chantAt = f.clock
      if (cue.text.startsWith('An old woman with a basket of eggs')) f.womanAt = f.clock
      if (cue.text.startsWith('Someone near the front shouts at you')) { // a man at the front of the crowd, nearest you, turns on you and shouts
        let best = -1, bd = Infinity
        sim.agents.forEach((a, i) => { if (a.mode === 'stand' || a.mode === 'drift') { const d = Math.hypot(a.x - fp.pos.x, a.z - fp.pos.z) + (a.m.startsWith('woman') ? 3 : 0); if (d < bd) { bd = d; best = i } } })
        f.heckler = best; f.heckleAt = f.clock
      }
      ev.current({ kind: 'cue', cue }) }
    // Lyle's morning: once you have walked away from the door, Mr. Chen does not call after you (the rest of his lines are dropped)
    if (st === 'stroll' && Math.hypot(fp.pos.x - MR_CHEN_DOOR.x, fp.pos.z - MR_CHEN_DOOR.z) > 8) f.cues = cues.length
    // a timed line waits for the one before it to be said out (voiced lines run longer than reading time)
    while (!story.paused && f.cues < cues.length && t >= cues[f.cues].at && f.clock - f.lastCue >= f.lastVoice + 0.4) {
      const cue = cues[f.cues++]
      if (!(lyle && cue.who === 'Mr. Chen' && story.lyle.met)) emit(cue) // once the sergeant has stopped him, he is not beside you to translate
    }
    // Lyle's morning walk: each place when you come near it (not on a clock, Jenny), once, never on top of another line
    // (Mr. Chen stays at the door: once you are well away from him, a place you walk up to may cut his line short)
    const leftChen = speaker.who === 'Mr. Chen' && Math.hypot(fp.pos.x - MR_CHEN_DOOR.x, fp.pos.z - MR_CHEN_DOOR.z) > 6
    if (st === 'stroll' && !story.paused && (f.clock - f.lastCue > f.lastLen || leftChen)) {
      const lw = lyWalk.current
      const near = (id: (typeof STROLL_PLACES)[number]['id']) =>
        id === 'corner' ? Math.hypot(fp.pos.x - LYLE_COP.x, fp.pos.z - LYLE_COP.z) < 4.5 // walking up to the constable at the corner
          : id === 'tout' ? lw.alongside // the puller has caught you up
            : id === 'shake' ? lw.speakAt > 0 // straight after he has spoken
              : id === 'student' ? Math.abs(fp.pos.x - LEAFLETER.x) < 5 // level with the student across the road
                : fp.pos.x < -12 // in sight of the station
      const i = STROLL_PLACES.findIndex((pc, k) => !lw.done[k] && near(pc.id))
      if (i >= 0) {
        const pc = STROLL_PLACES[i]
        lw.done[i] = true
        if (pc.id === 'corner') { lw.lineAt = f.clock; lw.glanceAt = f.clock + (pc.text.indexOf('He glances') / pc.text.length) * voiceSeconds(pc.who, pc.text) } // on "He glances at your hat"
        if (pc.id === 'tout') lw.speakAt = f.clock // "Ricsha, master? Ricsha?"
        if (pc.id === 'shake') { lw.phase = 'drop'; lw.shakeAt = f.clock + 0.3 } // "You shake your head without looking, and he drops back"
        if (pc.id === 'student') lw.studentAt = f.clock // "Across the road a student is handing printed sheets…"
        emit(pc)
      }
    }
    // Bhag after the firing, "By the east pier the student from the rickshaw is sitting against the stone": you step a pace out of
    // the line (the constables beside you stood between you and the pier: Jenny) and your eyes go to him
    if (story.as === 'bhag' && st === 'after' && story.beat === 'bhag.after' && story.line >= 3 && !story.paused) {
      const k = Math.min(1, dt * 2), sx = LINE[BHAG_SPOT].x, sz = LINE[BHAG_SPOT].z + 0.9
      fp.pos.x += (sx - fp.pos.x) * k; fp.pos.z += (sz - fp.pos.z) * k
      const lx = chen.pos.x - fp.pos.x, lz = chen.pos.z - fp.pos.z, ly = chen.pos.y + 0.75 - (fp.pos.y + fp.eye)
      fp.yaw += Math.atan2(Math.sin(Math.atan2(-lx, -lz) - fp.yaw), Math.cos(Math.atan2(-lx, -lz) - fp.yaw)) * Math.min(1, dt * 2.5)
      fp.pitch += (Math.atan2(ly, Math.hypot(lx, lz)) - fp.pitch) * Math.min(1, dt * 2.5)
    }
    if (st === 'afternoon') {
      if (t > 27 && chen.state === 'speak') chen.state = 'go'
      if (t > 27) for (const a of sim.agents) if (a.mode === 'stand' && !a.drifted) { a.mode = 'drift'; a.drifted = true; a.tx = a.x + (GATE.x - a.x) * 0.3; a.tz = Math.max(a.z + (GATE.z + 1.4 - a.z) * 0.3, a.x > -20.4 && a.x < -13.4 ? -5.9 : -8.0) }
      if (lyle) {
        // the sergeant hears you when you reach him, or calls you over if you hang back; the gate comes once you are behind the line
        if (!story.lyle.met && !story.paused && t > ROWE_HEARS_AT && (Math.hypot(fp.pos.x - ROWE_GATE.x, fp.pos.z - ROWE_GATE.z) < ROWE_ASK_DIST || t > ROWE_COMES_AT)) { story.lyle.met = true; f.metAt = t; ev.current({ kind: 'rowe' }) }
        if (story.lyle.behind && t > 34) { story.stage = 'gate'; murmur(1, 4) }
      } else if ((t > 34 && (!bhag || (f.cues >= cues.length && f.clock - f.lastCue > 3))) || (!bhag && t > 27 && Math.hypot(fp.pos.x - GATE.x, fp.pos.z - GATE.z) < 6.5)) { story.stage = 'gate'; murmur(1, 4) } // Bhag: once the line's last cue (after the chant) has been read
    }
    // (Lyle: not before the inspector's line has been said out: at 10.5 s the order cut it off mid-sentence, Jenny)
    if (st === 'gate' && !f.choice && t > GATE_CHOICE_AT && (!lyle || (f.cues >= cues.length && f.clock - f.lastCue >= f.lastVoice + 0.6))) {
      f.choice = true
      if (lyle) { emit(LYLE_ORDER); story.stage = 'volley' } // no choice for Lyle at the order: he is a spectator behind the rifles
      else ev.current({ kind: 'gateChoice' })
    }
    if (st === 'volley') {
      if (t < 0.1) murmur(0, 0.25) // two seconds of silence
      if (!f.volley && t > (lyle ? Math.max(2, voiceSeconds(LYLE_ORDER.who, LYLE_ORDER.text) + 0.4) : 2)) { // (Lyle: once "he gives the order to fire" is said)
        f.volley = true
        f.shots = volley({ shots: 44, spread: 10 }).map((x) => t + x) // 44 by the police count; how long it lasted is not known. Kept for the muzzle flashes
        story.shake = bhag && story.bhag.fire === 'fire' ? 1.25 : lyle ? 0.75 : 1 // your own rifle kicks too; behind the line, a flinch
        // the front of the crowd, by the gate (never by the east pier, where Chen Liang is found): these fall
        const front = sim.agents.filter((a) => a.x > -20.6 && a.x < -13.0 && Math.hypot(a.x - GATEPOST.x, a.z - GATEPOST.z) > 3.2)
          .sort((a, b) => Math.hypot(a.x - GATE.x, a.z - GATE.z) - Math.hypot(b.x - GATE.x, b.z - GATE.z))
        const R3 = rng(5301925)
        const placed: { x: number; z: number }[] = []
        // men and women both (the front was all women once, by chance): one woman at most, the rest men. The thirteen
        // named dead were men; the wounded were not all
        let women = 0, men = 0
        for (const a of front) {
          if (placed.length >= FALLEN_N * BODY_AT.length) break
          if (Math.hypot(a.x - fp.pos.x, a.z - fp.pos.z) < 1.0) continue // not on top of you
          const woman = a.m.startsWith('woman')
          if (woman ? women >= 1 : men >= FALLEN_N - 1) continue
          // which way they go down: not into the line, not across the kerb, not onto another body or you; else away from the east pier
          const score = (side: 1 | -1) => {
            let worst = 0
            for (const d of BODY_AT) {
              const [x, z] = headAt(a, side, d)
              if (z < -7.6 || Math.abs(z) > 5 !== Math.abs(a.z) > 5 || Math.hypot(x - fp.pos.x, z - fp.pos.z) < 0.9 || placed.some((p) => Math.hypot(x - p.x, z - p.z) < 0.8)) worst = -Infinity
            }
            const [hx, hz] = headAt(a, side, 1.3)
            return worst + Math.hypot(hx - GATEPOST.x, hz - GATEPOST.z) + R3.range(0, 0.6)
          }
          const s1 = score(1), s2 = score(-1)
          if (s1 === -Infinity && s2 === -Infinity) continue // no room to fall here: the next one along
          const side: 1 | -1 = s1 >= s2 ? 1 : -1
          for (const d of BODY_AT) { const [x, z] = headAt(a, side, d); placed.push({ x, z }) }
          if (woman) women++; else men++
          a.fall = { at: 0.08 + (placed.length / BODY_AT.length - 1) * 0.42 + R3.range(0, 0.3), u: 0, side, spin: R3.range(1.2, 1.4), bend: Math.round(R3.range(0.05, 0.2) * 20) / 20 }
        }
        for (const a of sim.agents) if (!a.fall) { a.mode = 'run'; a.speed = (a.runV ?? a.walkV * 1.45) * (1 + Math.random() * 0.12) } // the crowd breaks and runs past you (a captured Run if the model has one; else a hurried walk)
        crowd.circles = LINE.map((l) => ({ x: l.x, z: l.z, r: 0.3 }))
        sim.bodies.length = 0
      }
      if (f.volley) for (const a of sim.agents) if (a.fall && (a.mode === 'stand' || a.mode === 'drift') && t > 2 + a.fall.at) {
        a.mode = 'fall'
        const idle = a.actions.Idle?.getClip(), sitc = a.actions.Sit?.getClip()
        if (idle && sitc && !a.actions.Lie) a.actions.Lie = a.mixer.clipAction(lieClip(idle, sitc, a.fall.bend))
        play(a, 'Lie', FALL_SECONDS * 0.6)
        // where the body will be: the runners go round it, and so do you
        for (const d of [0.25, 0.75, 1.25]) { const [x, z] = headAt(a, a.fall.side, d); sim.bodies.push({ x, z }); crowd.circles.push({ x, z, r: 0.28 }) }
      }
      // hit, he stumbles from where he stood to the gatepost and sits on its plinth (ChenActor walks him there); he was set
      // down on it in one frame before, and seemed to jump across
      if (f.volley && chen.state !== 'down' && chen.state !== 'hurt' && chen.state !== 'carried' && chen.state !== 'gone' && !story.escape && t > (f.shots[0] ?? 2) + 0.4) chen.state = 'hurt'
      if (!f.after && t > 14) { f.after = true; murmur(0.15, 4); ev.current({ kind: 'after' }) }
    }

    // ---------- your rifle (Bhag Singh): at the ready across the body; raised and kicking if you fire, lowered if not
    if (fpRifle.current) {
      const g = fpRifle.current
      g.visible = bhag && afternoon
      if (g.visible) {
        const down = st === 'volley' && (story.bhag.fire === 'lower' || t >= 9) ? 1 : 0 // lowered, or grounded once it is over
        const aim = st === 'volley' && story.bhag.fire === 'fire' && t > 1.2 && t < 9 ? 1 : 0
        f.pose += ((aim ? 1 : -down) - f.pose) * Math.min(1, dt * 3)
        const kick = st === 'volley' && story.bhag.fire === 'fire' ? Math.max(0, 1 - Math.abs(t - 2.05) * 8) : 0
        const up = Math.max(0, f.pose), dn = Math.max(0, -f.pose)
        g.position.set(0.36 - 0.24 * up, -0.6 + 0.3 * up - 0.35 * dn, -0.95 + 0.25 * up + 0.06 * kick)
        g.rotation.set(1.15 - 1.15 * up + 0.45 * dn + 0.18 * kick, 0.25 - 0.22 * up, 0.8 - 0.78 * up)
      }
    }

    if (fpBundle.current) { // "You stop in front of the constable and hold the bundle out before he asks"
      const on = zb === 'noon.hand' && zl === 0
      f.heldW += ((on ? 1 : 0) - f.heldW) * Math.min(1, dt * 5)
      fpBundle.current.visible = f.heldW > 0.02
      fpBundle.current.position.set(0, -0.6 + 0.32 * f.heldW, -0.42 - 0.12 * f.heldW)
      fpBundle.current.rotation.set(0.25, 0, 0)
    }
    // ---------- your own hand and notebook (Bhag's morning): "You wave her on" / "You wave them on" / "You write it in your notebook"
    if (story.beat + story.line !== f.lineKey) { f.lineKey = story.beat + story.line; f.lineAt = f.clock }
    if (fpHand.current && fpBook.current && fpPencil.current) {
      const ww = f.womanAt >= 0 ? f.clock - f.womanAt - 2.4 : -1, lw2 = f.clock - f.lineAt
      const wave = bhag && st === 'post' ? (ww >= 0 && ww < 1.5 ? ww : story.beat === 'bhag.wave' && story.line === 2 && lw2 < 1.5 ? lw2 : -1) : -1
      f.handW += ((wave >= 0 ? 1 : 0) - f.handW) * Math.min(1, dt * 8)
      const h = fpHand.current
      h.visible = f.handW > 0.02
      if (h.visible) {
        const p2 = Math.max(0, wave), sw = Math.sin(p2 * 8)
        h.position.set(0.2 + 0.1 * sw, -0.55 + 0.38 * f.handW, -0.5)
        h.rotation.set(0.15, 0.1, -0.35 + 0.45 * sw)
      }
      const writing = bhag && st === 'post' && story.beat === 'bhag.name' && story.line >= 2
      f.bookW += ((writing ? 1 : 0) - f.bookW) * Math.min(1, dt * 5)
      const b = fpBook.current
      b.visible = f.bookW > 0.02
      if (b.visible) {
        b.position.set(0.02, -0.5 + 0.2 * f.bookW, -0.4)
        b.rotation.set(0.95, 0, 0.05)
        const wr = story.line === 3 ? f.clock - f.lineAt : 0
        fpPencil.current.position.set(-0.03 + ((wr * 0.05) % 0.07), 0, -0.01 + Math.sin(wr * 14) * 0.006)
        if (story.line === 3 && !story.paused) {
          if (wr < 2.6) fp.pitch += (-0.62 - fp.pitch) * Math.min(1, dt * 2.5) // your eyes go down to the page
          else if (wr < 5.5) { // then up, across the road to the sergeant, who nods
            const lx = sim.rowe.root.position.x - fp.pos.x, lz = sim.rowe.root.position.z - fp.pos.z, k = Math.min(1, dt * 2.5)
            fp.yaw += Math.atan2(Math.sin(Math.atan2(-lx, -lz) - fp.yaw), Math.cos(Math.atan2(-lx, -lz) - fp.yaw)) * k
            fp.pitch += (Math.atan2(1.6 - (fp.pos.y + fp.eye), Math.hypot(lx, lz)) - fp.pitch) * k
          }
        }
      }
    }

    // ---------- Edward Lyle's day: Mr. Chen (at the door in the morning; at your shoulder in the afternoon until the
    // sergeant stops him; with his brother at the pier afterwards), Mr. Wu at his shop, and your cane
    const mc = sim.mrChen
    mc.root.visible = lyle && (st === 'stroll' || st === 'office' || st === 'afternoon' || st === 'gate' || st === 'volley' || st === 'after')
    if (mc.root.visible) {
      const p = mc.root.position
      let want = mc.root.rotation.y, moving = 0, bend = 0
      if (st === 'office') { // noon: standing by your desk, facing you
        p.set(MR_CHEN_OFFICE.x, OFFICE.floor, MR_CHEN_OFFICE.z)
        want = Math.atan2(OFFICE_SEAT.x - p.x, OFFICE_SEAT.z - p.z)
      } else if (st === 'stroll') {
        p.set(MR_CHEN_DOOR.x, 0.12, MR_CHEN_DOOR.z)
        want = Math.atan2(fp.pos.x - p.x, fp.pos.z - p.z)
      } else if ((st === 'volley' && f.volley && t > (fired.current.shots[0] ?? 2) + 0.6) || st === 'after') { // after the first shots
        // he goes to his brother: walks to his side along the station front (not between him and the road), and once his
        // brother is down on the plinth, stoops over him with a hand on his shoulder (below). He was set there in one frame before
        // once his brother is down: crouched at his left side and a little behind, close enough for a hand on his back
        const down = chen.state === 'down' && chen.back.x < 900, cy = 0.7, lx = Math.cos(cy), lz = -Math.sin(cy), bx = -Math.sin(cy), bz = -Math.cos(cy)
        // at his left and a little in front (toward the road, where you see them), not behind him (Jenny), close enough to reach
        const tx = down ? chen.back.x + lx * 0.42 - bx * 0.2 : GATEPOST.x + 0.8, tz = down ? chen.back.z + lz * 0.42 - bz * 0.2 : GATEPOST.z - 0.15
        const dx = tx - p.x, dz = tz - p.z, d = Math.hypot(dx, dz)
        if (d > 0.08) { const v = Math.min(1.6, 0.5 + d * 1.5), s = Math.min(d, v * dt); p.x += (dx / d) * s; p.z += (dz / d) * s; moving = v; want = Math.atan2(dx, dz) }
        else { want = Math.atan2(chen.back.x - p.x, chen.back.z - p.z); bend = down ? 1 : 0 }
        p.y = 0.12
      } else if (!story.lyle.met) { // half a pace behind you, on your left, toward the road; when he speaks to you he steps up
        // to your front left, where you can see him, and turns to you (Jenny: "(beside you) That is my brother" from nobody in view)
        // ... (Jenny, later: keep him in front of you the whole time, facing you, not moving about): a place at your front left
        // set by the way to the gate, not by where you look, so turning your head does not send him walking; he steps only
        // once you have moved on a little
        const gx = ROWE_GATE.x - fp.pos.x, gz = ROWE_GATE.z - fp.pos.z, gl = Math.hypot(gx, gz) || 1
        const fx = gx / gl, fz = gz / gl
        const ahead = 1.7, left = 0.8
        const tx = fp.pos.x + fx * ahead + fz * left, tz = Math.max(-8.0, Math.min(8.0, fp.pos.z + fz * ahead - fx * left))
        const dx = tx - p.x, dz = tz - p.z, d = Math.hypot(dx, dz)
        const mcs = mcStep.current
        if (d > 3) { p.set(tx, groundY(tz), tz); mcs.on = false } // first frame of the afternoon
        else if (d > 0.9 || (mcs.on && d > 0.2)) { mcs.on = true; const v = Math.min(2.4, 0.6 + d * 1.4); p.x += (dx / d) * v * dt; p.z += (dz / d) * v * dt; moving = v; want = Math.atan2(dx, dz) }
        else { mcs.on = false; want = Math.atan2(fp.pos.x - p.x, fp.pos.z - p.z) } // facing you
        p.y += (groundY(p.z) - p.y) * Math.min(1, dt * 10)
      } else want = Math.atan2(ROWE_GATE.x - p.x, ROWE_GATE.z - p.z) // stopped by the sergeant's hand: he watches the gate
      mc.root.rotation.y += Math.atan2(Math.sin(want - mc.root.rotation.y), Math.cos(want - mc.root.rotation.y)) * Math.min(1, dt * 4)
      const wv = Number(mc.data.walk_speed) || 1.1
      // crouched beside his brother: the Sit clip with his feet on the ground is a low squat (the gown hides the legs)
      if (moving > 0.3) play(mc, 'Walk', 0.25, Math.max(0.6, moving / wv)); else if (bend) play(mc, 'Sit', 0.8, 1); else play(mc, 'Idle', 0.35, 1)
      mc.mixer.update(dt)
      mrChenAt.copy(p)
      // crouched by him (Jenny: the stoop with a straight arm read as pushing): turned to him, leaning in, his head near his
      // brother's, one hand on his back with the elbow bent (over the Sit clip, eased in and out)
      const mb = mcBend.current
      mb.w += (bend - mb.w) * Math.min(1, dt * 1.5)
      if (mb.w > 0.01) {
        mb.arms ??= arms(mc)
        mc.root.updateMatrixWorld(true)
        const w = ease(mb.w), ry = mc.root.rotation.y, fx = Math.sin(ry), fz = Math.cos(ry)
        aimBone(mc.model.getObjectByName('spine_03') ?? undefined, tmp.d.set(fx * 0.42, 0.9, fz * 0.42).normalize(), w)
        const back = chen.back // between his brother's shoulder blades (ChenActor)
        const side = (back.x - p.x) * Math.cos(ry) - (back.z - p.z) * Math.sin(ry) >= 0 ? 'l' : 'r' // the arm on his side (the figure's left is +x at yaw 0)
        const ua = mb.arms[`upperarm_${side}`], la = mb.arms[`lowerarm_${side}`], hd = mb.arms[`hand_${side}`]
        if (ua && la && hd && back.x < 900) {
          // two-bone reach, so the hand lands on him (aimed only, it stopped short in the air: Jenny), the elbow down and out
          const S = ua.getWorldPosition(tmp.v).clone(), l1 = S.distanceTo(la.getWorldPosition(tmp.p)), l2 = tmp.p.distanceTo(hd.getWorldPosition(tmp.h))
          const st = tmp.p.subVectors(back, S), dd = Math.min(st.length(), l1 + l2 - 1e-3), u = st.normalize()
          const a = (l1 * l1 - l2 * l2 + dd * dd) / (2 * dd), hh = Math.sqrt(Math.max(0, l1 * l1 - a * a))
          const out = tmp.h.set(side === 'l' ? Math.cos(ry) : -Math.cos(ry), -1, side === 'l' ? -Math.sin(ry) : Math.sin(ry)) // down, and away from his body
          out.addScaledVector(u, -out.dot(u)).normalize()
          const E = S.clone().addScaledVector(u, a).addScaledVector(out, hh)
          aimBone(ua, tmp.d.subVectors(E, S).normalize(), w)
          aimBone(la, tmp.d.subVectors(back, la.getWorldPosition(tmp.e)).normalize(), w)
        }
      }
      lod(mc, p.distanceTo(camera.position))
    }
    if (!mc.root.visible) mrChenAt.set(999, 0, 999)
    sim.wu.root.visible = lyle && st === 'stroll'
    if (sim.wu.root.visible) {
      const d = Math.hypot(fp.pos.x - WU.x, fp.pos.z - WU.z)
      let want = d < 5 ? Math.atan2(fp.pos.x - WU.x, fp.pos.z - WU.z) : Math.PI
      // "(he nods at a printed sheet pasted on his shutter)": the body turns half way to the sheet, the head the rest,
      // and he nods once
      wuNod.current = story.wuNod ? wuNod.current + dt : 0
      const toSheet = Math.atan2(WU_HANDBILL.x - WU.x, WU_HANDBILL.z - WU.z)
      if (wuNod.current > 0) want += 0.5 * Math.atan2(Math.sin(toSheet - want), Math.cos(toSheet - want))
      sim.wu.root.rotation.y += Math.atan2(Math.sin(want - sim.wu.root.rotation.y), Math.cos(want - sim.wu.root.rotation.y)) * Math.min(1, dt * 2)
      sim.wu.mixer.update(dt)
      const head = sim.wu.model.getObjectByName('head')
      if (head && wuNod.current > 0) {
        const w = Math.min(1, wuNod.current / 0.5)
        sim.wu.root.updateMatrixWorld(true)
        const hp = head.getWorldPosition(new Vector3())
        const dir = new Vector3(WU_HANDBILL.x - hp.x, WU_HANDBILL.y - hp.y, WU_HANDBILL.z - hp.z).normalize()
        const ry = sim.wu.root.rotation.y, fwd = new Vector3(Math.sin(ry), 0, Math.cos(ry))
        const turn = new Quaternion().setFromUnitVectors(fwd, dir).slerp(new Quaternion(), 1 - 0.8 * w)
        const tn = wuNod.current - 0.6 // the nod: down and back up, once
        const nod = tn > 0 && tn < 0.7 ? Math.sin((tn / 0.7) * Math.PI) * 0.32 : 0
        const right = new Vector3(Math.cos(ry), 0, -Math.sin(ry)).applyQuaternion(turn)
        const qw = head.getWorldQuaternion(new Quaternion()).premultiply(turn).premultiply(new Quaternion().setFromAxisAngle(right, nod))
        head.quaternion.copy(head.parent!.getWorldQuaternion(new Quaternion()).invert().multiply(qw))
      }
      lod(sim.wu, d)
    }
    if (cane.current) { // held at your right side, the tip swinging a little with your stride; you see it when you look down
      const c = cane.current
      c.visible = lyle && st !== 'office' && st !== 'photo'
      if (c.visible) {
        f.caneSwing += dt * 6.5 * Math.sqrt(fp.moving)
        c.position.set(fp.pos.x, fp.pos.y, fp.pos.z)
        c.rotation.set(0, fp.yaw, 0)
        c.children[0].rotation.x = 0.3 + Math.sin(f.caneSwing * 0.5) * 0.22 * Math.min(1, fp.moving / 2)
      }
    }

    // ---------- the line at the gate
    // at the order the line brings its rifles up to the shoulder, fires (a flash at a muzzle for each of the 44 shots),
    // and lowers them: from any of the three places you can see who is firing
    const lastShot = f.shots.length ? Math.max(...f.shots) : 12 // the volley's ragged single shots tail off over ~10 s
    const aim = st === 'volley' ? ease((t - 0.6) / 1.0) * (1 - ease((t - lastShot - 0.5) / 1.5)) : 0
    const m4 = tmp.m, qr = tmp.q, sc = tmp.s, pos = tmp.p
    for (let i = 0; i < sim.line.length; i++) {
      const r = sim.line[i]
      r.root.visible = afternoon && !(bhag && i === BHAG_SPOT)
      if (!r.root.visible) { if (rifles.current) { m4.makeScale(0, 0, 0); rifles.current.setMatrixAt(i, m4); flashes.current?.setMatrixAt(i, m4) } continue }
      r.mixer.update(dt)
      r.root.updateMatrixWorld(true)
      const A = sim.lineArms[i], fwd = tmp.v.set(0, 0, 1), side = tmp.h.set(1, 0, 0) // the line faces the street (+z)
      if (aim > 0) {
        aimBone(A.upperarm_r, _up.copy(fwd).multiplyScalar(0.45).addScaledVector(side, -0.55).add(tmp.d.set(0, -0.55, 0)).normalize(), aim) // elbow out to the right
        aimBone(A.lowerarm_r, _up.copy(fwd).multiplyScalar(0.55).addScaledVector(side, 0.55).add(tmp.d.set(0, 0.25, 0)).normalize(), aim)  // hand back to the stock
        aimBone(A.upperarm_l, _up.copy(fwd).multiplyScalar(0.75).addScaledVector(side, -0.15).add(tmp.d.set(0, -0.45, 0)).normalize(), aim) // left hand under the barrel
        aimBone(A.lowerarm_l, _up.copy(fwd).multiplyScalar(0.95).addScaledVector(side, -0.25).add(tmp.d.set(0, 0.1, 0)).normalize(), aim)
      }
      if (rifles.current) {
        const s0 = r.root.scale.x, l = LINE[i]
        // at the order: butt by the right foot, upright; aimed: along +z at the shoulder, butt at the shoulder
        const ox = l.x - 0.2 * s0, oy = 0.12 + 0.62 * s0, oz = l.z + 0.2 * s0
        const hr = A.hand_r?.getWorldPosition(tmp.e) ?? tmp.e.set(l.x + 0.15, 1.35, l.z + 0.25)
        const ax = hr.x - 0.03, ay = hr.y + 0.06, az = hr.z + 0.62 * s0
        pos.set(ox + (ax - ox) * aim, oy + (ay - oy) * aim, oz + (az - oz) * aim)
        qr.setFromAxisAngle(side, (Math.PI / 2) * aim * 0.97) // tipped from upright to level, a touch down
        rifles.current.setMatrixAt(i, m4.compose(pos, qr, sc.set(s0, s0, s0)))
        if (flashes.current) { // a flash at the muzzle for 70 ms at each shot that falls to this rifle
          const hit = aim > 0.8 && f.shots.some((x, k) => k % sim.line.length === i && t >= x && t < x + 0.08)
          tmp.d.set(0, 0.62 * s0 + 0.08, 0).applyQuaternion(qr).add(pos)
          flashes.current.setMatrixAt(i, m4.compose(tmp.d, qr, sc.setScalar(hit ? 1 : 0)))
        }
      }
      lod(r, r.root.position.distanceTo(camera.position))
    }
    if (rifles.current) { rifles.current.visible = afternoon; rifles.current.instanceMatrix.needsUpdate = true }
    if (flashes.current) { flashes.current.visible = afternoon; flashes.current.instanceMatrix.needsUpdate = true }

    // ---------- crowd motion
    // ---------- talking: the jaw moves while a line of his is on screen (as Chen Liang's does in ChenActor)
    // ---------- the inspector, a pace in front of the line (Zhou's and Bhag's afternoons): "Stop!", his hand up, palm out; at the
    // order to fire it comes down hard. His mouth moves while he shouts (the lines about him are narrated, so not by speaker.who)
    const inspOn = !lyle && afternoon
    sim.insp.root.visible = inspOn
    const inspShouts = inspOn && ((st === 'gate' && (bhag ? (t > 0.8 && t < 6) || story.beat === 'order' : story.beat === 'gate')) || (story.beat === 'after.stay' && story.line === 0))
    if (inspOn) {
      const I = sim.insp
      if (story.beat === 'after.stay') { // "The inspector comes forward from the line, shouting"
        const ip = I.root.position, gx = INSPECTOR.x, gz = INSPECTOR.z + 2.6, dx = gx - ip.x, dz = gz - ip.z, d = Math.hypot(dx, dz)
        if (d > 0.05) { const s2 = Math.min(d, 1.2 * dt); ip.x += (dx / d) * s2; ip.z += (dz / d) * s2; play(I, 'Walk', 0.3, 1) } else play(I, 'Watch', 0.3, 1)
      } else if (st !== 'after' && st !== 'volley') { I.root.position.set(INSPECTOR.x, 0.12, INSPECTOR.z); play(I, 'Watch', 0.3, 1) }
      I.mixer.update(dt)
      const up = st === 'gate' && (bhag ? t > 0.8 : story.beat === 'gate') && story.beat !== 'order' ? 1 : 0
      const down = st === 'gate' && story.beat === 'order' ? 1 : 0
      f.inspUp += (up - f.inspUp) * Math.min(1, dt * 5)
      f.inspDown += (down - f.inspDown) * Math.min(1, dt * 9)
      I.root.updateMatrixWorld(true)
      const ry = I.root.rotation.y, fwd = tmp.d.set(Math.sin(ry), 0, Math.cos(ry))
      if (f.inspUp > 0.01) {
        aimBone(sim.inspArms.upperarm_r, tmp.h.copy(fwd).multiplyScalar(0.92).add(_up.set(0, 0.22, 0)).normalize(), ease(f.inspUp))
        aimBone(sim.inspArms.lowerarm_r, tmp.h.copy(fwd).multiplyScalar(0.3).add(_up.set(0, 0.95, 0)).normalize(), ease(f.inspUp))
      }
      if (f.inspDown > 0.01) {
        aimBone(sim.inspArms.upperarm_r, tmp.h.copy(fwd).multiplyScalar(0.9).add(_up.set(0, -0.3, 0)).normalize(), f.inspDown)
        aimBone(sim.inspArms.lowerarm_r, tmp.h.copy(fwd).add(_up.set(0, -0.12, 0)).normalize(), f.inspDown)
      }
      lod(I, I.root.position.distanceTo(camera.position))
      if (bhag && st === 'gate' && t > 0.8 && t < 3.4 && !story.paused) { // "The inspector beside you shouts": your eyes go to him
        const ip = I.root.position, lx = ip.x - fp.pos.x, lz = ip.z - fp.pos.z, k = Math.min(1, dt * 2.5)
        fp.yaw += Math.atan2(Math.sin(Math.atan2(-lx, -lz) - fp.yaw), Math.cos(Math.atan2(-lx, -lz) - fp.yaw)) * k
        fp.pitch += (0.02 - fp.pitch) * k
      }
    }
    if (!sim.talkers.length) for (const [rig, who] of [[sim.mrChen, 'Mr. Chen'], [sim.wu, 'Mr. Wu'], [sim.rowe, 'Sergeant Rowe'], [sim.cop, 'The constable'], [sim.insp, 'The inspector']] as const) sim.talkers.push({ rig, who, jaws: sim.jawsOf(rig), v: 0 })
    for (const tk of sim.talkers) {
      const now = performance.now() / 1000
      const want = (tk.who === 'The inspector' ? inspShouts : speaker.who === tk.who) && tk.rig.root.visible ? Math.max(0, Math.sin(now * 13) * 0.5 + Math.sin(now * 7.3) * 0.3 + 0.1) * 0.5 : 0
      tk.v += (want - tk.v) * Math.min(1, dt * 18)
      for (const j of tk.jaws) if (j.m.morphTargetInfluences) j.m.morphTargetInfluences[j.i] = tk.v
    }

    // ---------- after the firing: two of his classmates come back for him from the east and walk him away between them
    // ("Two of his classmates come for him" / "two students are carrying him away"); your eyes go to them
    const aft = st === 'volley' || st === 'after' // (the aftermath runs on in the volley stage)
    if (!aft && f.fetchers) f.fetchers = null
    if (story.fetch !== null && aft && !f.fetchers && chen.state === 'down') {
      const ran = sim.agents.filter((a) => !a.fall && (a.mode === 'gone' || a.mode === 'run')) // two who ran, coming back
      const pool = ran.length >= 2 ? ran : sim.agents.filter((a) => !a.fall && a.mode !== 'fall' && a.mode !== 'down')
      const pick = [...pool.filter((a) => a.m.startsWith('jacket')), ...pool.filter((a) => !a.m.startsWith('jacket'))].slice(0, 2)
      pick.forEach((a, i) => { a.mode = 'fetch'; a.x = GATEPOST.x + 7 + i * 0.9; a.z = -6.0 - i * 0.6; a.yaw = -Math.PI / 2 })
      f.fetchers = pick; f.fetchAt = f.clock
    }
    if (f.fetchers && f.fetchers.length && chen.state === 'down' && f.fetchers.every((a) => a.mode === 'carry')) {
      chen.leaveTo.set(GATEPOST.x + 7, 0, -1.8); chen.state = 'carried' // out into the road and away east (in sight of the line, past the line's own men)
    }
    if (f.fetchers && (chen.state === 'down' || chen.state === 'carried') && f.clock - f.fetchAt < 16 && !story.paused && !story.tipped) { // (not once you are back at your rickshaw)
      const lx = chen.pos.x - fp.pos.x, lz = chen.pos.z - fp.pos.z, ly = chen.pos.y + 0.9 - (fp.pos.y + fp.eye), k = Math.min(1, dt * 2)
      fp.yaw += Math.atan2(Math.sin(Math.atan2(-lx, -lz) - fp.yaw), Math.cos(Math.atan2(-lx, -lz) - fp.yaw)) * k
      fp.pitch += (Math.atan2(ly, Math.hypot(lx, lz)) - fp.pitch) * k
    }
    // Zhou's 'stay': "Someone pulls you back by the arm" (back from the gate, with a jolt)
    if (story.beat === 'after.stay' && story.line === 0 && f.pullAt < 0) { f.pullAt = f.clock; story.shake = Math.max(story.shake, 0.5) }
    if (story.beat !== 'after.stay') f.pullAt = -1
    else if (f.clock - f.pullAt < 0.4) fp.pos.z = Math.min(-1.2, fp.pos.z + 2 * dt)

    for (const a of sim.agents) {
      a.root.visible = afternoon && a.mode !== 'gone'
      if (!a.root.visible) continue
      if (a.mode === 'stand' || a.mode === 'drift') {
        // Lyle pushing in ("People look round at you, and step aside"): whoever is in your way turns to look and makes room
        if (lyle && st === 'afternoon' && !story.lyle.met && a.mode === 'stand' && !a.stepped && !a.drifted) {
          const ox = a.x - fp.pos.x, oz = a.z - fp.pos.z, od = Math.hypot(ox, oz)
          if (od < 1.8 && od > 1e-3) {
            a.stepped = true; a.lookUntil = f.clock + 2.6; a.mode = 'drift'
            const fx2 = -Math.sin(fp.yaw), fz2 = -Math.cos(fp.yaw), lx2 = fz2, lz2 = -fx2, sgn = ox * lx2 + oz * lz2 >= 0 ? 1 : -1 // a sidestep, off your line
            a.tx = a.x + lx2 * sgn * 0.6; a.tz = Math.max(-7.8, Math.min(-1.2, a.z + lz2 * sgn * 0.6))
          }
        }
        if (a.mode === 'drift') {
          const dx = a.tx - a.x, dz = a.tz - a.z, d = Math.hypot(dx, dz)
          // the captured walk at its own pace (slowed, its long strides read as lunges); on arrival, stand
          if (d > 0.05) { const s = Math.min(d, a.walkV * dt); a.x += (dx / d) * s; a.z += (dz / d) * s; play(a, 'Walk', 0.3, 1) }
          else { a.mode = 'stand'; play(a, 'Idle', 0.4, 1, true) }
        }
        const fx = st === 'afternoon' && t < 27 ? SPEAK.x : GATE.x, fz = st === 'afternoon' && t < 27 ? SPEAK.z : GATE.z
        const look = (a.lookUntil ?? 0) > f.clock
        const want = look ? Math.atan2(fp.pos.x - a.x, fp.pos.z - a.z) : Math.atan2(fx - a.x, fz - a.z)
        a.yaw += Math.atan2(Math.sin(want - a.yaw), Math.cos(want - a.yaw)) * Math.min(1, dt * (look ? 3 : 1.5))
      } else if (a.mode === 'fetch' || a.mode === 'carry') { // one on each side of him: to the pier, then walking him away
        const sd = f.fetchers && f.fetchers.indexOf(a) === 0 ? 1 : -1
        const going = chen.state === 'carried', cy = going ? chen.yaw : Math.PI / 2
        const tx = chen.pos.x + Math.cos(cy) * 0.45 * sd, tz = chen.pos.z - Math.sin(cy) * 0.45 * sd
        const dx = tx - a.x, dz = tz - a.z, d = Math.hypot(dx, dz)
        if (d > 0.03) { const s2 = Math.min(d, (going ? Math.min(2, 0.6 + d * 2) : a.walkV) * dt); a.x += (dx / d) * s2; a.z += (dz / d) * s2 }
        if (a.mode === 'fetch' && d < 0.1) a.mode = 'carry'
        const want = going ? chen.yaw : d > 0.1 ? Math.atan2(dx, dz) : Math.atan2(chen.pos.x - a.x, chen.pos.z - a.z)
        a.yaw += Math.atan2(Math.sin(want - a.yaw), Math.cos(want - a.yaw)) * Math.min(1, dt * 4)
        play(a, going || d > 0.1 ? 'Walk' : 'Idle', 0.3, going ? 0.6 / a.walkV : 1)
        if (chen.state === 'gone') a.mode = 'gone'
      } else if (a.mode === 'run') {
        const want = Math.atan2(1, (0.5 - a.z) * 0.15) // east, drifting toward the middle of the road
        a.yaw += Math.atan2(Math.sin(want - a.yaw), Math.cos(want - a.yaw)) * Math.min(1, dt * 4)
        a.x += Math.sin(a.yaw) * a.speed * dt; a.z += Math.cos(a.yaw) * a.speed * dt
        for (const b of sim.bodies) { const dx = a.x - b.x, dz = a.z - b.z, d = Math.hypot(dx, dz); if (d < 0.6 && d > 1e-4) { a.x += (dx / d) * (0.6 - d); a.z += (dz / d) * (0.6 - d) } }
        if (a.runV) play(a, 'Run', 0.2, a.speed / a.runV); else play(a, 'Walk', 0.15, a.speed / a.walkV)
        if (a.x > 36) a.mode = 'gone'
      } else if (a.fall) { // 'fall', then 'down': the knees go first (the Lie cross-fade), then the body goes over sideways and turns face down, faster as it goes
        const fl = a.fall
        if (a.mode === 'fall') { fl.u = Math.min(1, fl.u + dt / FALL_SECONDS); if (fl.u >= 1) a.mode = 'down' }
        const e = fl.u * fl.u
        qYaw.setFromAxisAngle(UP, a.yaw); qRoll.setFromAxisAngle(FWD, fl.side * (Math.PI / 2) * e); qSpin.setFromAxisAngle(UP, -fl.side * fl.spin * e)
        a.root.quaternion.copy(qYaw).multiply(qRoll).multiply(qSpin)
        a.root.position.set(a.x, (Math.abs(a.z) > 5 ? 0.12 : 0) + LIE_LIFT * e, a.z)
        if (a.mode === 'fall') a.mixer.update(dt) // once down, the pose is not animated again: they lie still
        lod(a, a.root.position.distanceTo(camera.position))
        continue
      }
      a.root.position.set(a.x, Math.abs(a.z) > 5 ? 0.12 : 0, a.z)
      a.root.rotation.y = a.yaw
      a.mixer.update(dt)
      if (a.mode === 'carry' && chen.back.x < 900) { // the near arm round his back
        a.root.updateMatrixWorld(true)
        const sd = f.fetchers && f.fetchers.indexOf(a) === 0 ? 'r' : 'l', arm = sim.agentArms[sim.agents.indexOf(a)]
        for (const b of [`upperarm_${sd}`, `lowerarm_${sd}`]) { const bone = arm[b]; if (bone) aimBone(bone, tmp.v.subVectors(chen.back, bone.getWorldPosition(tmp.h)).normalize(), 1) }
      }
      // the slogan (cue.sfx 'chant'): everyone in the crowd shouts it with a fist up, pumping on the beat of
      // 打倒 帝國主義 / 收回 租界 (about 1.1 s a phrase), each a little off the others, some with the left arm
      const ch = f.clock - f.chantAt
      const ai = sim.agents.indexOf(a)
      let jawV = 0
      const hk = f.clock - f.heckleAt
      if (ai === f.heckler && hk >= 0 && hk < 4.5 && (a.mode === 'stand' || a.mode === 'drift')) { // the heckler: faces you, a fist up, shouting
        const want = Math.atan2(fp.pos.x - a.x, fp.pos.z - a.z)
        a.yaw += Math.atan2(Math.sin(want - a.yaw), Math.cos(want - a.yaw)) * Math.min(1, dt * 5); a.root.rotation.y = a.yaw
        const w = ease(hk / 0.4) * (1 - ease((hk - 3.8) / 0.6)), arm = sim.agentArms[ai]
        jawV = w * (0.35 + 0.4 * Math.abs(Math.sin(hk * Math.PI * 3.6)))
        a.root.updateMatrixWorld(true)
        const sn = Math.sin(a.yaw), cs = Math.cos(a.yaw), beat = Math.max(0, Math.sin((hk / 0.45) * Math.PI))
        aimBone(arm.upperarm_r, tmp.d.set(sn * 0.55 - cs * 0.15, 0.8, cs * 0.55 + sn * 0.15).normalize(), w)
        aimBone(arm.lowerarm_r, tmp.e.set(sn * (0.3 + 0.35 * beat), 0.95, cs * (0.3 + 0.35 * beat)).normalize(), w)
        if (hk < 3 && !story.paused) { // your eyes go to him
          const lx = a.x - fp.pos.x, lz = a.z - fp.pos.z, k = Math.min(1, dt * 2.5)
          fp.yaw += Math.atan2(Math.sin(Math.atan2(-lx, -lz) - fp.yaw), Math.cos(Math.atan2(-lx, -lz) - fp.yaw)) * k
          fp.pitch += (Math.atan2(1.55 - (fp.pos.y + fp.eye), Math.hypot(lx, lz)) - fp.pitch) * k
        }
      }
      if (ch >= 0 && ch < 7 && a.mode !== 'run' && !a.fall) {
        const i = ai, arm = sim.agentArms[i]
        const w = ease((ch - (i % 5) * 0.12) / 0.5) * (1 - ease((ch - 5.6) / 0.9))
        jawV = w * (0.3 + 0.45 * Math.abs(Math.sin((ch + i * 0.03) * Math.PI * 4.4))) // open on every syllable, never quite shut
        if (w > 0.01) {
          a.root.updateMatrixWorld(true)
          const left = i % 3 === 1, sd = left ? 'l' : 'r'
          const sn = Math.sin(a.yaw), cs = Math.cos(a.yaw), side = left ? 1 : -1 // the figure's own left is +x at yaw 0
          const beat = Math.max(0, Math.sin(((ch - (i % 7) * 0.05) / 0.55) * Math.PI)) // up on each half-phrase
          tmp.d.set(sn * 0.35 + cs * 0.18 * side, 0.92, cs * 0.35 - sn * 0.18 * side).normalize()
          aimBone(arm[`upperarm_${sd}`], tmp.d, w)
          tmp.e.set(sn * (0.15 + 0.3 * beat) + cs * 0.05 * side, 1, cs * (0.15 + 0.3 * beat) - sn * 0.05 * side).normalize()
          aimBone(arm[`lowerarm_${sd}`], tmp.e, w)
        }
      }
      for (const j of sim.agentJaws[ai]) if (j.m.morphTargetInfluences) j.m.morphTargetInfluences[j.i] = jawV
      lod(a, a.root.position.distanceTo(camera.position))
    }
    for (let i = 0; i < sim.agents.length && st !== 'volley' && st !== 'after'; i++) { sim.circles[i].x = sim.agents[i].x; sim.circles[i].z = sim.agents[i].z }
  }, -1) // before ChenActor, which sits in the cart seat computed here

  return (
    <group ref={group}>
      <instancedMesh ref={flashes} args={[undefined, undefined, LINE.length]} visible={false} frustumCulled={false}>
        <sphereGeometry args={[0.07, 8, 6]} />
        <meshBasicMaterial color="#ffd796" toneMapped={false} transparent opacity={0.9} depthWrite={false} />
      </instancedMesh>
      <instancedMesh ref={rifles} args={[undefined, undefined, LINE.length]} visible={false} castShadow>
        <boxGeometry args={[0.05, 1.24, 0.08]} />
        <meshStandardMaterial color="#4a3220" roughness={0.55} metalness={0.25} />
      </instancedMesh>
      <instancedMesh ref={leaflets} args={[undefined, undefined, LEAFLETS]} visible={false} receiveShadow>
        <planeGeometry args={[0.19, 0.27]} />
        <meshStandardMaterial color="#e9e2cf" roughness={0.95} side={DoubleSide} />
      </instancedMesh>
      <group ref={litter} visible={false}>
        {/* a felt hat, a straw hat, a cloth shoe */}
        <group position={[-15.2, 0.03, -3.4]} rotation={[0.15, 0.6, 0.2]}>
          <mesh castShadow><cylinderGeometry args={[0.1, 0.11, 0.1, 18]} /><meshStandardMaterial color="#2a2622" roughness={0.9} /></mesh>
          <mesh position={[0, -0.045, 0]}><cylinderGeometry args={[0.18, 0.18, 0.01, 22]} /><meshStandardMaterial color="#2a2622" roughness={0.9} /></mesh>
        </group>
        <mesh position={[-18.6, 0.04, -5.6]} rotation={[0.5, 0, 0.3]} castShadow><coneGeometry args={[0.28, 0.12, 20]} /><meshStandardMaterial color="#c9b07a" roughness={0.95} /></mesh>
        <mesh position={[-13.4, 0.04, -4.6]} rotation={[0, 1.1, 0]} castShadow><boxGeometry args={[0.1, 0.07, 0.26]} /><meshStandardMaterial color="#1d1b19" roughness={0.9} /></mesh>
      </group>
      {/* Bhag Singh's rifle, held across the body (a Lee-Enfield in outline: stock, fore-end, barrel, bayonet lug) */}
      {/* Bhag Singh's own right hand, khaki sleeve, waving a rickshaw on; his notebook and pencil (children of the camera) */}
      <group ref={fpBundle} visible={false}>
        <mesh><boxGeometry args={[0.27, 0.075, 0.2]} /><meshStandardMaterial color="#33405a" roughness={0.95} /></mesh>
        {[-1, 1].map((sd) => <mesh key={sd} position={[sd * 0.15, -0.01, 0.03]}><boxGeometry args={[0.04, 0.07, 0.1]} /><meshStandardMaterial color="#a87a55" roughness={0.7} /></mesh>)}
      </group>
      <group ref={fpHand} visible={false}>
        <mesh position={[0, -0.03, 0.18]}><boxGeometry args={[0.08, 0.08, 0.34]} /><meshStandardMaterial color="#a8956a" roughness={0.9} /></mesh>
        <mesh position={[0, 0.035, -0.015]}><boxGeometry args={[0.072, 0.115, 0.028]} /><meshStandardMaterial color="#6e452e" roughness={0.7} /></mesh>
        <mesh position={[-0.047, 0.0, -0.01]} rotation-z={0.6}><boxGeometry args={[0.022, 0.05, 0.022]} /><meshStandardMaterial color="#6e452e" roughness={0.7} /></mesh>
      </group>
      <group ref={fpBook} visible={false}>
        <mesh position={[0, -0.004, 0]}><boxGeometry args={[0.125, 0.008, 0.165]} /><meshStandardMaterial color="#3a2a1e" roughness={0.8} /></mesh>
        <mesh rotation-x={-Math.PI / 2}><planeGeometry args={[0.118, 0.158]} /><meshStandardMaterial map={sim.bookTex} roughness={0.95} /></mesh>
        <group ref={fpPencil}>
          <mesh position={[0, 0.012, 0]} rotation={[Math.PI / 2, 0, -0.5]}><cylinderGeometry args={[0.004, 0.004, 0.13, 6]} /><meshStandardMaterial color="#c79a2c" roughness={0.6} /></mesh>
          <mesh position={[0.03, 0.03, 0.035]}><boxGeometry args={[0.06, 0.035, 0.07]} /><meshStandardMaterial color="#6e452e" roughness={0.7} /></mesh>
        </group>
      </group>
      <group ref={fpRifle} visible={false}>
        <mesh position={[0, -0.01, 0.32]}><boxGeometry args={[0.04, 0.085, 0.32]} /><meshStandardMaterial color="#4a3220" roughness={0.6} /></mesh>
        <mesh position={[0, 0.01, -0.12]}><boxGeometry args={[0.032, 0.04, 0.56]} /><meshStandardMaterial color="#563a24" roughness={0.6} /></mesh>
        <mesh position={[0, 0.025, -0.47]} rotation-x={Math.PI / 2}><cylinderGeometry args={[0.009, 0.009, 0.2, 10]} /><meshStandardMaterial color="#2b2b2d" metalness={0.7} roughness={0.35} /></mesh>
        <mesh position={[0, 0.04, 0.06]}><boxGeometry args={[0.03, 0.03, 0.12]} /><meshStandardMaterial color="#2b2b2d" metalness={0.7} roughness={0.35} /></mesh>
      </group>
      {/* Edward Lyle's cane (malacca, a silver collar, a crook), pivoting at the hand by his right hip */}
      <group ref={cane} visible={false}>
        <group position={[0.27, 0.86, -0.16]}>
          <mesh position={[0, -0.44, 0]} castShadow><cylinderGeometry args={[0.011, 0.008, 0.88, 10]} /><meshStandardMaterial color="#5a3a22" roughness={0.45} /></mesh>
          <mesh position={[0, 0.005, 0]}><cylinderGeometry args={[0.014, 0.014, 0.035, 12]} /><meshStandardMaterial color="#b9b3a6" metalness={0.85} roughness={0.3} /></mesh>
          <mesh position={[0, 0.03, -0.045]} rotation={[0, Math.PI / 2, 0]} castShadow><torusGeometry args={[0.045, 0.011, 8, 16, Math.PI]} /><meshStandardMaterial color="#5a3a22" roughness={0.45} /></mesh>
        </group>
      </group>
      {/* the granite plinth at the foot of the west gate pier, where Chen Liang is found */}
      <mesh ref={plinth} position={[GATEPOST.x, 0.12 + 0.21, GATEPOST.z - 0.05]} visible={false} receiveShadow castShadow>
        <boxGeometry args={[0.75, 0.42, 0.55]} />
        <meshStandardMaterial color="#8d8a82" roughness={0.9} />
      </mesh>
    </group>
  )
}

MODELS.forEach((m) => useGLTF.preload(modelUrl(m)))
