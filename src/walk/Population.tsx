import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js'
import {
  AnimationMixer, BackSide, Color, DataTexture, Frustum, Group, LoopRepeat, Matrix4, MeshBasicMaterial, MeshToonMaterial, NearestFilter, Quaternion,
  RedFormat, SkinnedMesh, Sphere, Vector3, type AnimationAction, type Bone, type Material, type MeshStandardMaterial, type Object3D, type Texture,
} from 'three'
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { CAST, LANES, MODELS, PAVE_BAND, PEOPLE_STYLE, RICKSHAW_LANE, RICKSHAW_SPAN, TURN, modelUrl, type CastMember, type Rickshaw, type Stander, type Tints, type Walker } from './PopulationCast'
import { chen, crowd, fp, groundY, parked } from './scene'
import { POLES } from './LouzaSection'
import { CHECKPOINT, story } from './day'
import { WU } from './lyle'
import { speaker } from './SpeakerFocus'
import { lockFeet, makeFeet, resetFeet, restoreFeet, type Feet } from './PopulationFeet'

/**
 * The street's population (design v2): pedestrians on both pavements, rickshaws in the road lanes,
 * Old Xu at his load, the sentries at the Louza gate. Each person is one skinned mesh with one material
 * (1 draw call + 1 shadow call); far people update their animation less often and are hidden past 44 m
 * or outside the view. Walkers keep to the pavements, step round obstacles (or stop) and turn at the
 * section ends; rickshaws keep their lane and slow / stop for the player. The player collides with all.
 *
 * Feet: a walk clip is played at timeScale = speed / clip speed, so the stride always matches the ground
 * (the clips are captured walks, retargeted with planted feet moving at exactly the clip speed;
 * docs/people-notes.md). Near walkers also lock their planted feet in the world (PopulationFeet), so turning,
 * slowing and stopping don't skate; they lean into turns, start on a passing step, and each person has their
 * own size (stride) and, for look-alike twins, a second captured walk.
 */

type Rig = { root: Group; model: Object3D; meshes: SkinnedMesh[]; lod0: SkinnedMesh[]; lod1: SkinnedMesh[]; lod: 0 | 1; mixer: AnimationMixer; actions: Record<string, AnimationAction>; cur: string; acc: number; tick: number; shadow: boolean; data: Record<string, unknown> }
type WalkerA = Rig & { c: Walker; x: number; z: number; yaw: number; dir: 1 | -1; speed: number; v: number; wait: number; clear: number; stuck: number
  clip: string; contact?: { l: string; r: string }; feet: Feet | null; bank: number }
type StandA = Rig & { c: Stander; x: number; z: number; yaw: number; head?: Bone; headBase: Quaternion; look: number; attend: boolean }
type RickA = Rig & { c: Rickshaw; x: number; z?: number; dir: 1 | -1; speed: number; mode: 'pull' | 'walk' | 'stop'; wheels: { bone: Bone; rest: Quaternion; axis: Vector3 }[]; angle: number; vPull: number; vWalk: number; wheelR: number; passenger?: Rig }

const SHOW_DIST = 44, SHADOW_ON = 20, SHADOW_OFF = 23, BODY_R = 0.3, LOD_FAR = 15, LOD_NEAR = 13, FEET_NEAR = 16
const tmpQ = new Quaternion(), tmpQ2 = new Quaternion(), tmpV = new Vector3(), up = new Vector3(0, 1, 0)
const frustum = new Frustum(), pv = new Matrix4(), sphere = new Sphere()
const wrapAngle = (a: number) => Math.atan2(Math.sin(a), Math.cos(a))

function userDataOf(scene: Object3D) {
  let d: Record<string, unknown> = {}
  scene.traverse((o) => { if (o.userData && 'variant' in o.userData) d = o.userData })
  return d
}

/** Per-instance garment tint: the atlas texel × (tint / the slot's base colour), slot from the `_slot` attribute. */
const created: Material[] = [] // per-instance tinted clones, disposed when the street unmounts

function tintMaterial(src: Material, base: Record<string, string> | undefined, tints?: Tints) {
  const m = src as MeshStandardMaterial
  if (m.alphaTest > 0) m.alphaToCoverage = true
  if (!tints || !base) return m
  const t = m.clone()
  created.push(t)
  const ratios = [1, 2, 3, 4].map((i) => {
    const want = tints[i as 1 | 2 | 3 | 4], b = base[String(i)]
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
  t.customProgramCacheKey = () => 'people-tint'
  return t
}

// ------------------------------------------------------------------------------------------------ ink style
// ?people=ink: the people drawn like a 1920s picture-story book. Cel shading in three tones (no gloss) and an
// ink outline: a back-face shell pushed out along the skinned normal, alpha-tested with the person's own atlas
// so brows and hair edges stay drawn rather than becoming black cards. +1 draw call per visible person.
const INK = PEOPLE_STYLE !== 'real'
const COMIC = PEOPLE_STYLE === 'comic'
const INK_COLOR = new Color(PEOPLE_STYLE === 'comic' ? '#120d0b' : '#1d1612')
let tones: DataTexture | null = null
function toneRamp() {
  if (!tones) {
    // light shadows: a wash, not a hole (comic: exactly two tones, like the reference)
    tones = COMIC ? new DataTexture(new Uint8Array([200, 255]), 2, 1, RedFormat) : new DataTexture(new Uint8Array([165, 215, 255]), 3, 1, RedFormat)
    tones.minFilter = tones.magFilter = NearestFilter
    tones.needsUpdate = true
  }
  return tones
}
// the sun's direction for the two tones, fixed (the morning sun of Lights): drawn people don't take the
// street's photographic light and shade, they are flat colour with one shadow tone, like the reference
const SUN_DIR = new Vector3(14, 26, 14).normalize()
function inkMaterial(src: Material): Material {
  const s = src as MeshStandardMaterial
  if (!COMIC) {
    const m = new MeshToonMaterial({ map: s.map, alphaTest: s.alphaTest, side: s.side, gradientMap: toneRamp() })
    m.alphaToCoverage = s.alphaTest > 0
    created.push(m)
    return m
  }
  const m = new MeshBasicMaterial({ map: s.map, alphaTest: s.alphaTest, side: s.side })
  m.alphaToCoverage = s.alphaTest > 0
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uSun = { value: SUN_DIR }
    // (skinned meshes: MeshBasic already computes the skinned objectNormal, for its env-map path)
    sh.vertexShader = 'varying vec3 vNw;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n\tvNw = normalize(mat3(modelMatrix) * objectNormal);')
    sh.fragmentShader = 'uniform vec3 uSun;\nvarying vec3 vNw;\n' + sh.fragmentShader.replace('#include <map_fragment>',
      '#include <map_fragment>\n\tfloat lit = step(0.12, dot(normalize(vNw) * (gl_FrontFacing ? 1.0 : -1.0), uSun));\n\tdiffuseColor.rgb *= mix(0.78, 1.0, lit);')
  }
  m.customProgramCacheKey = () => 'people-comic'
  created.push(m)
  return m
}
const outlines = new Map<Texture | null, MeshBasicMaterial>()
function outlineMaterial(src: Material, width: number) {
  const map = (src as MeshStandardMaterial).map ?? null
  const key = map
  let m = outlines.get(key)
  if (!m) {
    m = new MeshBasicMaterial({ color: INK_COLOR, map, alphaTest: 0.5, side: BackSide })
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uInk = { value: width }
      // ~2 px on screen at any distance: the push grows with the distance to the camera
      sh.vertexShader = 'uniform float uInk;\n' + sh.vertexShader.replace('#include <skinning_vertex>', '#include <skinning_vertex>\n\tfloat inkD = length((modelMatrix * vec4(transformed, 1.0)).xyz - cameraPosition);\n\ttransformed += normalize(objectNormal) * max(0.0035, uInk * inkD);')
      // the map only supplies alpha: the shell is ink
      sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n\tdiffuseColor.rgb = diffuse;')
    }
    m.customProgramCacheKey = () => 'people-ink-outline'
    outlines.set(key, m)
    created.push(m)
  }
  return m
}
function addOutline(m: SkinnedMesh, width: number) {
  const o = new SkinnedMesh(m.geometry, outlineMaterial(m.material as Material, width))
  o.bind(m.skeleton, m.bindMatrix)
  o.name = m.name + '_ink'
  o.position.copy(m.position); o.quaternion.copy(m.quaternion); o.scale.copy(m.scale)
  o.frustumCulled = false
  o.castShadow = o.receiveShadow = false
  m.parent!.add(o)
  return o
}

function makeRig(gltf: GLTF, tints?: Tints): Rig {
  const model = cloneSkinned(gltf.scene)
  const data = userDataOf(gltf.scene)
  const meshes: SkinnedMesh[] = []
  const inks: [SkinnedMesh, SkinnedMesh][] = []
  model.traverse((o) => {
    const m = o as SkinnedMesh
    if (m.isSkinnedMesh) {
      m.frustumCulled = false // culled per person below (skinned bounds would be wrong)
      m.castShadow = true
      m.receiveShadow = true
      const base = INK ? inkMaterial(m.material as Material) : (m.material as Material)
      m.material = tintMaterial(base, data.slots as Record<string, string>, tints)
      meshes.push(m)
    }
  })
  if (INK) for (const m of meshes) inks.push([m, addOutline(m, COMIC ? 0.0019 : 0.0028)])
  const mixer = new AnimationMixer(model)
  const actions: Record<string, AnimationAction> = {}
  for (const clip of gltf.animations) {
    const a = mixer.clipAction(clip)
    a.setLoop(LoopRepeat, Infinity)
    actions[clip.name] = a
  }
  const root = new Group()
  root.add(model)
  const lod1 = meshes.filter((m) => /_lod1$/.test(m.name) || /_lod1$/.test(m.parent?.name ?? ''))
  const lod0 = meshes.filter((m) => !lod1.includes(m))
  // outline shells switch with their mesh (they never cast shadows, so they stay out of `meshes`)
  for (const [m, o] of inks) (lod1.includes(m) ? lod1 : lod0).push(o)
  for (const m of lod1) m.visible = false
  return { root, model, meshes, lod0, lod1, lod: 0, mixer, actions, cur: '', acc: 0, tick: Math.floor(Math.random() * 3), shadow: true, data }
}

/** LOD with hysteresis: the decimated mesh (≈20% of the triangles) beyond 15 m, the full one inside 13 m. */
function setLod(r: Rig, d: number) {
  if (!r.lod1.length) return
  const want = r.lod === 0 ? (d > LOD_FAR ? 1 : 0) : d < LOD_NEAR ? 0 : 1
  if (want === r.lod) return
  r.lod = want
  for (const m of r.lod0) m.visible = want === 0
  for (const m of r.lod1) m.visible = want === 1
}

function play(r: Rig, name: string, fade = 0.25, timeScale = 1, randomStart = false, syncPhase = false, startAt?: number) {
  const next = r.actions[name]
  if (!next) return
  next.timeScale = timeScale
  if (r.cur === name) return
  const prev = r.actions[r.cur]
  next.reset().setEffectiveWeight(1)
  if (randomStart) next.time = Math.random() * next.getClip().duration
  else if (startAt !== undefined) next.time = startAt * next.getClip().duration
  // gait to gait (Pull <-> PullWalk): carry the stride phase across so the legs don't scissor in the fade
  else if (syncPhase && prev) next.time = (prev.time / prev.getClip().duration) * next.getClip().duration
  if (prev && fade > 0) { next.fadeIn(fade); prev.fadeOut(fade) } else prev?.stop()
  next.play()
  r.cur = name
}

const dev = { footLock: true }

/** GLB extras `walks` (people_build.py): {clip: {v, contact: {l, r}}}, contact = one "0"/"1" per frame. */
function parseWalks(raw: unknown): Record<string, { v: number; contact?: { l: string; r: string } }> {
  if (typeof raw !== 'string') return {}
  try { return JSON.parse(raw) } catch { return {} }
}
const hash01 = (s: string) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return ((h >>> 0) % 10007) / 10007 }

/** Which feet the walker's current pose plants: the walk clip's own flags, or both when standing / settling. */
function contactsOf(a: WalkerA): [boolean, boolean] {
  const w = a.actions[a.clip]
  // walking, or still mostly walking while fading into the stand: the clip's flags; standing: both feet
  if (!a.contact || !w || !w.isRunning() || w.getEffectiveWeight() < 0.5) return [true, true]
  const n = a.contact.l.length
  const f = Math.floor((w.time / w.getClip().duration) * n) % n
  return [a.contact.l[f] === '1', a.contact.r[f] === '1']
}

/** Static obstacles walkers steer round (poles, Old Xu's load, standing people). */
type Circle = { x: number; z: number; r: number; pole?: boolean }

export default function Population() {
  const gltfs = useGLTF(MODELS.map(modelUrl)) as unknown as GLTF[]
  const byModel = useMemo(() => Object.fromEntries(MODELS.map((m, i) => [m, gltfs[i]])), [gltfs])
  const { camera } = useThree()
  const group = useRef<Group>(null)

  const sim = useMemo(() => {
    const walkers: WalkerA[] = [], standers: StandA[] = [], ricks: RickA[] = []
    const statics: Circle[] = POLES.map(([x, z]) => ({ x, z, r: 0.16, pole: true }))
    for (const c of CAST as CastMember[]) {
      if (c.kind === 'walker') {
        const r = makeRig(byModel[c.model], c.tint)
        // which captured walk (look-alike twins take the model's second one), its speed and planted frames
        const walks = parseWalks(r.data.walks)
        const clip = c.walk && r.actions[c.walk] ? c.walk : 'Walk'
        // each person their own size (±4%, from the id): a taller person's stride is longer at the same cadence
        const size = 0.96 + 0.08 * hash01(c.id)
        r.root.scale.setScalar(size)
        const v = (walks[clip]?.v ?? (Number(r.data.walk_speed) || 1.0)) * size
        const a: WalkerA = { ...r, c, x: c.x, z: LANES[c.side][c.dir], yaw: c.dir === 1 ? Math.PI / 2 : -Math.PI / 2, dir: c.dir, speed: v * (c.pace ?? 1), v, wait: 0, clear: 0, stuck: 0,
          clip, contact: walks[clip]?.contact, feet: makeFeet(r.model), bank: 0 }
        play(a, clip, 0, c.pace ?? 1, true)
        walkers.push(a)
      } else if (c.kind === 'stand') {
        const r = makeRig(byModel[c.model], c.tint)
        let head: Bone | undefined
        r.model.traverse((o) => { if ((o as Bone).isBone && o.name === 'head') head = o as Bone })
        const a: StandA = { ...r, c, x: c.x, z: c.z, yaw: c.yaw, head, headBase: new Quaternion(), look: 0, attend: false }
        play(a, c.clip ?? 'Idle', 0, 1, true)
        standers.push(a)
        statics.push({ x: c.x, z: c.z, r: BODY_R })
        if (c.model === 'xu') {
          // his load sits 0.62 m in front of him (south): the stove and the sweet-potato basket
          const fz = c.z + 0.62
          statics.push({ x: c.x - 0.42, z: fz, r: 0.3 }, { x: c.x + 0.42, z: fz, r: 0.3 })
        }
      } else {
        const r = makeRig(byModel[c.model], c.tint)
        const wheels: RickA['wheels'] = []
        r.model.updateMatrixWorld(true)
        r.model.traverse((o) => {
          if ((o as Bone).isBone && /^wheel_[lr]$/.test(o.name)) {
            const bone = o as Bone
            const axis = new Vector3(1, 0, 0).applyQuaternion(bone.getWorldQuaternion(new Quaternion()).invert())
            wheels.push({ bone, rest: bone.quaternion.clone(), axis })
          }
        })
        const a: RickA = { ...r, c, x: c.x, dir: c.dir, speed: Number(r.data.pull_speed) || 2, mode: 'pull', wheels, angle: 0, vPull: Number(r.data.pull_speed) || 2, vWalk: Number(r.data.pullwalk_speed) || 1.25, wheelR: Number(r.data.wheel_r) || 0.55 }
        play(a, 'Pull', 0, 1, true)
        if (c.passenger) {
          const p = makeRig(byModel[c.passenger.model], c.passenger.tint)
          const seat = (r.data.seat as number[]) ?? [0, 0.45, -1.5]
          p.root.position.set(seat[0], seat[1], seat[2])
          play(p, 'Sit', 0, 1, true)
          r.root.add(p.root)
          a.passenger = p
        }
        ricks.push(a)
      }
    }
    for (const a of standers) if (a.head) a.headBase.copy(a.head.quaternion)
    const actors: (WalkerA | StandA | RickA)[] = [...walkers, ...standers, ...ricks]
    // colliders for the player, allocated once and updated in place each frame
    const circles = [...walkers.map((a) => ({ x: a.x, z: a.z, r: BODY_R })), ...statics.filter((c) => !c.pole)] // poles: FirstPerson
    const boxes = ricks.map(() => ({ x: 0, z: 0, yaw: 0, hx: 0.62, front: 0.45, back: 2.25 }))
    return { walkers, standers, ricks, statics, actors, circles, boxes, frame: 0 }
  }, [byModel])

  useEffect(() => {
    const g = group.current!
    for (const a of sim.actors) g.add(a.root)
    crowd.circles = sim.circles
    crowd.boxes = sim.boxes
    if (import.meta.env.DEV) {
      ;(window as unknown as Record<string, unknown>).__pop = {
        sim,
        agents: () => [...sim.walkers.map((a) => ({ id: a.c.id, model: a.c.model, x: +a.x.toFixed(2), z: +a.z.toFixed(2), speed: +a.speed.toFixed(2), clip: a.cur, vis: a.root.visible })),
          ...sim.ricks.map((a) => ({ id: a.c.id, model: a.c.model, x: +a.x.toFixed(2), z: RICKSHAW_LANE[a.dir], speed: +a.speed.toFixed(2), clip: a.cur, mode: a.mode, vis: a.root.visible })),
          ...sim.standers.map((a) => ({ id: a.c.id, model: a.c.model, x: a.x, z: a.z, clip: a.cur, look: +a.look.toFixed(2), vis: a.root.visible }))],
        // foot lock on/off (comparisons) and a probe of a walker's ankles (world) and the clip's planted flags
        footLock: (on: boolean) => { dev.footLock = on; for (const w of sim.walkers) if (w.feet) resetFeet(w.feet) },
        probe: (id: string) => {
          const w = sim.walkers.find((a) => a.c.id === id)
          if (!w?.feet) return null
          const p = w.feet.legs.map((l) => l.foot.getWorldPosition(new Vector3()).toArray().map((v) => +v.toFixed(4)))
          const b = w.feet.legs.map((l) => (l.foot.children[0] ?? l.foot).getWorldPosition(new Vector3()).toArray().map((v) => +v.toFixed(4)))
          return { clip: w.cur, x: +w.x.toFixed(3), z: +w.z.toFixed(3), yaw: +w.yaw.toFixed(3), speed: +w.speed.toFixed(3), bank: +w.bank.toFixed(3), contact: contactsOf(w), feet: p, balls: b }
        },
        place: (id: string, x: number, z?: number, dir?: 1 | -1) => {
          const w = sim.walkers.find((a) => a.c.id === id); if (w) { if (w.feet) resetFeet(w.feet); w.x = x; if (z !== undefined) w.z = z; if (dir) { w.dir = dir; w.yaw = dir === 1 ? Math.PI / 2 : -Math.PI / 2 } }
          const r = sim.ricks.find((a) => a.c.id === id); if (r) { r.x = x; if (dir) r.dir = dir }
        },
      }
    }
    return () => {
      for (const a of sim.actors) { g.remove(a.root); a.mixer.stopAllAction() }
      crowd.circles = []
      crowd.boxes = []
      for (const m of created.splice(0)) m.dispose()
      delete (window as unknown as Record<string, unknown>).__pop
    }
  }, [sim])

  useFrame((_, rawDt) => {
    const dt = Math.min(rawDt, 0.05)
    sim.frame++
    pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    frustum.setFromProjectionMatrix(pv)
    const px = fp.pos.x, pz = fp.pos.z

    // --- walkers: lanes, avoidance, turning at the ends
    // you and whoever you are talking to (Chen Liang, or Mr. Wu at his shop): keep out from between you
    const wu = story.as === 'lyle' && story.stage === 'stroll' && Math.hypot(px - WU.x, pz - WU.z) < 4
    talkAt.x = wu ? WU.x : chen.pos.x; talkAt.z = wu ? WU.z : chen.pos.z
    const talking = chen.state !== 'pace' || !!speaker.who || wu
    for (const a of sim.walkers) stepWalker(a, dt, sim.walkers, sim.statics, px, pz, talking)
    // --- rickshaws
    for (const a of sim.ricks) stepRickshaw(a, dt, sim.ricks, px, pz)
    // --- sentries and Old Xu glance at you when you come close
    for (const a of sim.standers) {
      const d = Math.hypot(px - a.x, pz - a.z), R = a.c.look ?? 0
      if (R) { if (!a.attend && d < R) a.attend = true; else if (a.attend && d > R + 1.5) a.attend = false }
      a.look += ((a.attend ? 1 : 0) - a.look) * Math.min(1, dt * 2.5)
      a.root.position.set(a.x, groundY(a.z), a.z)
      a.root.rotation.y = a.yaw
    }

    // --- visibility, throttled animation, shadows
    for (const a of sim.actors) {
      const isR = 'wheels' in a
      const cx = a.root.position.x + (isR ? Math.sin(a.root.rotation.y) * -1.0 : 0), cz = a.root.position.z + (isR ? Math.cos(a.root.rotation.y) * -1.0 : 0)
      const d = Math.hypot(cx - camera.position.x, cz - camera.position.z)
      sphere.center.set(cx, 0.9, cz)
      // near people keep a margin round the view so their shadows don't pop at the screen edge
      sphere.radius = (isR ? 2.6 : 1.4) + (d < SHADOW_OFF ? 1.6 : 0)
      const vis = d < SHOW_DIST && frustum.intersectsSphere(sphere)
      a.root.visible = vis
      if (!vis) {
        a.acc += dt
        // out of view the clip isn't sampled: forget the pins, they re-plant when the walker is seen again
        if ('feet' in a && (a as WalkerA).feet?.active) resetFeet((a as WalkerA).feet!)
        continue
      }
      setLod(a, d)
      if ('passenger' in a && a.passenger) setLod(a.passenger, d)
      const every = d < FEET_NEAR ? 1 : d < 28 ? 2 : 3
      a.acc += dt
      const feet = 'feet' in a ? (a as WalkerA).feet : null
      if (feet && feet.active && d >= FEET_NEAR) resetFeet(feet)
      if ((sim.frame + a.tick) % every === 0) {
        // the mixer may skip writing an unchanged value, so restore the head (and the IK'd legs) before
        // sampling, keep the sampled pose, and put the look / foot lock on top of it (never compounding)
        const st = 'headBase' in a ? (a as StandA) : null
        if (st?.head) st.head.quaternion.copy(st.headBase)
        if (feet) restoreFeet(feet)
        a.mixer.update(a.acc)
        if (st?.head) st.headBase.copy(st.head.quaternion)
        if ('passenger' in a && a.passenger) a.passenger.mixer.update(a.acc)
        // planted feet stay where they landed while the walker turns, slows or stops
        if (feet && d < FEET_NEAR && dev.footLock) {
          const w = a as WalkerA, act = w.actions[w.clip]
          const ground = act && act.isRunning() ? (w.v / w.root.scale.x) * act.timeScale * act.getEffectiveWeight() : 0
          lockFeet(feet, w.model, contactsOf(w), a.acc, ground)
        }
        a.acc = 0
        // the head turn goes on top of the freshly sampled pose (never accumulated across frames)
        if ('head' in a && a.head && a.look > 0.01) lookAt(a, camera.position)
      }
      const sh = a.shadow ? d < SHADOW_OFF : d < SHADOW_ON
      if (sh !== a.shadow) {
        a.shadow = sh
        for (const m of a.meshes) m.castShadow = sh
        if ('passenger' in a && a.passenger) for (const m of a.passenger.meshes) m.castShadow = sh
      }
      if (isR) spinWheels(a as RickA)
    }

    // --- colliders for the player (scene.crowd, resolved in FirstPerson), updated in place
    sim.walkers.forEach((a, i) => { sim.circles[i].x = a.x; sim.circles[i].z = a.z })
    sim.ricks.forEach((a, i) => { const b = sim.boxes[i]; b.x = a.x; b.z = a.z ?? RICKSHAW_LANE[a.dir]; b.yaw = a.root.rotation.y })
  })

  return <group ref={group} userData={{ part: 'population' }} />
}

// ------------------------------------------------------------------------------------------------ walkers
const LOOK = 3.4 // how far ahead a walker plans (the player walks at 2.1 m/s, so closing speeds reach ~3.5 m/s)
const IV: { lo: number; hi: number; ahead: number }[] = [] // blocked z-intervals ahead (reused every call)
let ivN = 0
function block(a: WalkerA, x0: number, x1: number, lo: number, hi: number) {
  // an obstacle occupying x0..x1 and z lo..hi; record it if any of it lies in the walker's look-ahead
  const ah0 = (x0 - a.x) * a.dir, ah1 = (x1 - a.x) * a.dir
  const near = Math.max(Math.min(ah0, ah1), -0.3), far = Math.max(ah0, ah1)
  if (far < -0.3 || near > LOOK) return
  const m = BODY_R + 0.14
  if (ivN === IV.length) IV.push({ lo: 0, hi: 0, ahead: 0 })
  const iv = IV[ivN++]
  iv.lo = lo - m; iv.hi = hi + m; iv.ahead = Math.max(0, near)
}
const inside = (z: number, skip: number) => { for (let i = 0; i < ivN; i++) if (i !== skip && z > IV[i].lo + 1e-3 && z < IV[i].hi - 1e-3) return true; return false }

const talkAt = { x: 0, z: 0 } // who you are talking to (set each frame before the walkers step)

function stepWalker(a: WalkerA, dt: number, all: WalkerA[], statics: Circle[], px: number, pz: number, talking: boolean) {
  const side = a.c.side
  const [zMin, zMax] = PAVE_BAND[side]
  // turn round at the section ends (they walk a small arc into the other lane)
  if (a.dir === 1 && a.x > TURN.east) a.dir = -1
  else if (a.dir === -1 && a.x < TURN.west) a.dir = 1
  let lane: number = LANES[side][a.dir]
  // keep clear of Chen Liang's pacing patch on the south pavement
  if (side === 's' && a.x > -1.5 && a.x < 8.5) lane = Math.max(lane, 7.3)
  const pace = a.c.pace ?? 1
  ivN = 0
  let follow = Infinity
  const circle = (x: number, z: number, r: number) => block(a, x - r, x + r, z - r, z + r)
  circle(px, pz, 0.34)
  circle(chen.pos.x, chen.pos.z, 0.36)
  // the story's meeting places keep a little room round them, so the person you are to meet is not lost in the crowd
  if (story.as === 'lyle' && story.stage === 'stroll') circle(WU.x, WU.z, 1.4)
  if (story.as === 'zhou' && (story.stage === 'pull' || story.stage === 'checkpoint')) circle(CHECKPOINT.x, CHECKPOINT.z, 1.4)
  // you in conversation: the strip between you and the speaker is taken, so nobody walks through the scene
  if (talking && side === 's') block(a, Math.min(px, talkAt.x) - 0.3, Math.max(px, talkAt.x) + 0.3, Math.min(pz, talkAt.z) - 0.35, Math.max(pz, talkAt.z) + 0.35)
  for (const s of statics) if (Math.abs(s.x - a.x) < LOOK + 1) circle(s.x, s.z, s.r)
  // two walkers facing each other in a narrow gap would each wait for the other: after 2 s stuck,
  // squeeze past people (statics and the player still count)
  const squeeze = a.stuck > 2
  for (const o of all) {
    if (squeeze) break
    if (o === a || o.c.side !== side || Math.abs(o.x - a.x) > LOOK + 1) continue
    if (o.dir === a.dir) {
      const ahead = (o.x - a.x) * a.dir
      if (ahead <= 0 || ahead > 1.6 || Math.abs(o.z - a.z) > 0.55) continue
      // much slower than us: overtake round them; otherwise follow at their pace
      if (o.speed < a.v * pace - 0.15) circle(o.x, o.z, BODY_R)
      else follow = Math.min(follow, ahead < 0.9 ? 0 : o.speed)
      continue
    }
    circle(o.x, o.z, BODY_R)
  }
  // pick the free z nearest the lane (and our current z), from the edges of every blocked interval
  let target = lane, blocked = false
  if (inside(lane, -1) || lane < zMin || lane > zMax) {
    let best = Infinity
    target = a.z
    for (let i = 0; i < ivN; i++) {
      for (const c of [IV[i].lo, IV[i].hi]) {
        if (c < zMin || c > zMax || inside(c, i)) continue
        const cost = Math.abs(c - lane) + 0.5 * Math.abs(c - a.z)
        if (cost < best) { best = cost; target = c }
      }
    }
    if (best === Infinity) for (let i = 0; i < ivN; i++) if (IV[i].ahead < 1.3) blocked = true
  }
  // the player stepping right in front: stop (with hysteresis); after a moment, edge round sideways
  const toP = (px - a.x) * a.dir, latP = Math.abs(pz - a.z)
  if (toP > 0.05 && toP < 0.95 && latP < 0.55) blocked = true
  if (blocked) { a.wait = Math.max(a.wait, 0.6); a.clear = 0 } else { a.wait = Math.max(0, a.wait - dt); a.clear += dt }
  a.stuck = a.wait > 0 ? a.stuck + dt : 0
  const edging = a.stuck > 1.5 && Math.abs(target - a.z) > 0.3 // waited long enough and there is room to one side
  const want = a.wait > 0 ? (edging ? a.v * 0.45 : 0) : Math.min(a.v * pace, follow)
  // ease speed; the clip's timeScale follows it, so the stride never slides
  a.speed += Math.sign(want - a.speed) * Math.min(Math.abs(want - a.speed), 2.2 * dt)
  if (a.speed < 0.22 && want === 0) a.speed = 0
  const k = edging ? 1.8 : 0.75 // edging round: turn ≥ 60° off the street, mostly sideways
  const dz = Math.max(-k, Math.min(k, (target - a.z) * (edging ? 4 : 1.6)))
  const wantYaw = a.speed > 0 || want > 0 ? Math.atan2(a.dir, dz) : a.yaw
  const dy = wrapAngle(wantYaw - a.yaw)
  // turn rate: a walking person turns on an arc (≈0.75 m radius at 1.2 m/s), not on the spot; edging round
  // someone turns faster
  a.yaw += Math.sign(dy) * Math.min(Math.abs(dy), (edging ? 2.4 : 1.6) * dt)
  if (a.speed > 0) {
    const nx = a.x + Math.sin(a.yaw) * a.speed * dt, nz = a.z + Math.cos(a.yaw) * a.speed * dt
    // never walk into the player or another walker; moving sideways away from them is always allowed
    let ok = true
    const dNext = Math.hypot(px - nx, pz - nz)
    if (dNext < 0.62 && dNext < Math.hypot(px - a.x, pz - a.z) && Math.abs(pz - nz) <= Math.abs(pz - a.z)) ok = false
    for (const o of all) {
      if (!ok || squeeze || o === a || o.c.side !== side || Math.abs(o.x - nx) > 0.7) continue
      const dn = Math.hypot(o.x - nx, o.z - nz)
      if (dn < 0.5 && dn < Math.hypot(o.x - a.x, o.z - a.z) && Math.abs(o.z - nz) <= Math.abs(o.z - a.z)) ok = false
    }
    if (ok) { a.x = nx; a.z = nz } else a.speed = 0
  }
  // starting from a stand: begin on a passing step (one foot under the body, the other swinging through), not
  // with the legs scissored apart
  if (a.speed > 0) play(a, a.clip, 0.22, a.speed / a.v, false, false, a.cur === a.clip ? undefined : (Math.random() < 0.5 ? 0.22 : 0.72) + Math.random() * 0.06)
  else play(a, 'Idle', 0.3)
  // lean into the turn (centripetal: tan θ = v ω / g), eased
  const yawRate = dt > 0 ? wrapAngle(a.yaw - a.root.rotation.y) / dt : 0
  const bankWant = Math.max(-0.12, Math.min(0.12, -(a.speed * yawRate) / 9.8))
  a.bank += (bankWant - a.bank) * Math.min(1, dt * 6)
  a.model.rotation.z = a.bank
  a.z = Math.max(zMin, Math.min(zMax, a.z))
  a.root.position.set(a.x, groundY(a.z), a.z)
  a.root.rotation.y = a.yaw
}

// ------------------------------------------------------------------------------------------------ rickshaws
function stepRickshaw(a: RickA, dt: number, all: RickA[], px: number, pz: number) {
  // the lane, pulled out round your own rickshaw where it stands at the kerb (Zhou's morning)
  const lane = RICKSHAW_LANE[a.dir]
  const near = parked.on && Math.abs(parked.z - lane) < 1.3 && a.x > parked.x0 - 3.5 && a.x < parked.x1 + 3.5
  const wantZ = near ? parked.z - 1.35 * Math.sign(parked.z - lane || 1) : lane
  a.z = a.z ?? lane
  a.z += Math.sign(wantZ - a.z) * Math.min(Math.abs(wantZ - a.z), 0.9 * dt)
  const z = a.z
  // distance from the puller's chest to whatever is ahead in the lane
  let d = Infinity
  if (Math.abs(pz - z) < 1.3) { const t = (px - a.x) * a.dir - 0.45; if (t > -1.0) d = Math.min(d, Math.max(0, t)) }
  for (const o of all) {
    if (o === a || o.dir !== a.dir) continue
    const t = (o.x - a.x) * a.dir - 2.5 // their cart trails 2.3 m behind them
    if (t > -1) d = Math.min(d, Math.max(0, t))
  }
  // hysteresis on the mode so a player hovering at a threshold doesn't make him stutter
  // (distances sized for the brisker pulls, 2.4 / 1.5 m/s, braking at 1.6 m/s²)
  if (a.mode === 'pull') { if (d < 7) a.mode = 'walk'; if (d < 2.8) a.mode = 'stop' }
  else if (a.mode === 'walk') { if (d < 2.8) a.mode = 'stop'; else if (d > 9.5) a.mode = 'pull' }
  else if (d > 4) a.mode = 'walk'
  const want = a.mode === 'pull' ? a.vPull : a.mode === 'walk' ? a.vWalk : 0
  a.speed += Math.sign(want - a.speed) * Math.min(Math.abs(want - a.speed), 1.6 * dt)
  if (a.speed < 0.3 && want === 0) a.speed = 0
  if (a.speed === 0) play(a, 'PullIdle', 0.3)
  else if (a.speed > (a.vPull + a.vWalk) / 2 + (a.cur === 'Pull' ? -0.1 : 0.1)) play(a, 'Pull', 0.25, a.speed / a.vPull, false, true)
  else play(a, 'PullWalk', 0.25, a.speed / a.vWalk, false, true)
  a.x += a.dir * a.speed * dt
  a.angle += (a.speed * dt) / a.wheelR
  // beyond the street's end and out of sight: come back in at the other end, if that is out of sight too
  const past = a.dir === 1 ? a.x > RICKSHAW_SPAN.east : a.x < RICKSHAW_SPAN.west
  if (past) {
    const entry = a.dir === 1 ? RICKSHAW_SPAN.west : RICKSHAW_SPAN.east
    if (unseen(a.x, z, px, pz) && unseen(entry, z, px, pz) && all.every((o) => o === a || o.dir !== a.dir || Math.abs(o.x - entry) > 6)) a.x = entry
  }
  a.root.position.set(a.x, 0, z)
  a.root.rotation.y = a.dir === 1 ? Math.PI / 2 : -Math.PI / 2
}

/** Somewhere a rickshaw can vanish or appear: out of the view frustum (current frame) or beyond the draw distance. */
function unseen(x: number, z: number, px: number, pz: number) {
  if (Math.hypot(px - x, pz - z) > SHOW_DIST + 3) return true
  sphere.center.set(x - Math.sign(x) * 1.0, 0.9, z)
  sphere.radius = 3.0
  return Math.hypot(px - x, pz - z) > 20 && !frustum.intersectsSphere(sphere)
}

function spinWheels(a: RickA) {
  for (const w of a.wheels) w.bone.quaternion.copy(w.rest).multiply(tmpQ.setFromAxisAngle(w.axis, a.angle))
}

// ------------------------------------------------------------------------------------------------ attention
function lookAt(a: StandA, cam: Vector3) {
  const head = a.head!
  a.model.updateMatrixWorld(true)
  head.getWorldPosition(tmpV)
  const want = Math.atan2(cam.x - tmpV.x, cam.z - tmpV.z)
  const rel = Math.max(-0.8, Math.min(0.8, wrapAngle(want - a.yaw))) * a.look // ≤ 46°, eased in and out
  tmpQ.setFromAxisAngle(up, rel)
  head.getWorldQuaternion(tmpQ2).premultiply(tmpQ)
  head.parent!.getWorldQuaternion(tmpQ).invert()
  head.quaternion.copy(tmpQ.multiply(tmpQ2))
}

