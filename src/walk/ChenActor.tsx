import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { AnimationClip, AnimationMixer, Bone, BoxGeometry, CanvasTexture, SRGBColorSpace, SphereGeometry, LoopRepeat, Mesh, MeshStandardMaterial, Quaternion, Vector3, type AnimationAction, type Object3D } from 'three'
import { ATTEND_DIST, PACE, RELEASE_DIST, WALK_SPEED, chen, fp, groundY } from './scene'
import { GATE, GATEPOST, SPEAK, story } from './day'

const HURT_SPEED = 0.6 // m/s: hit, he goes slowly (the Walk clip slowed to match, so the feet don't slide)
import { HANDBILL, LEAFLETER } from './lyle'
import { PEOPLE_V } from './PopulationCast'

/**
 * The street walkers' Sit clip, fitted to Chen Liang: rotations only, so his bones keep their own lengths,
 * plus the Root / pelvis translation scaled by the ratio of the two pelvis heights.
 */
function sitClip(sitter: { scene: Object3D; animations: AnimationClip[] }, own: { scene: Object3D }) {
  const src = sitter.animations.find((c) => c.name === 'Sit')
  if (!src) return []
  const hip = (s: Object3D) => s.getObjectByName('pelvis')?.position.y || 1
  const k = hip(own.scene) / hip(sitter.scene)
  const tracks = src.tracks.filter((tr) => tr.name.endsWith('.quaternion') || /^(Root|pelvis)\.position$/.test(tr.name)).map((tr) => {
    if (!tr.name.endsWith('.position')) return tr
    const c = tr.clone()
    for (let i = 0; i < c.values.length; i++) c.values[i] *= k
    return c
  })
  return [new AnimationClip('Sit', src.duration, tracks)]
}

const ease = (x: number) => { const c = Math.min(1, Math.max(0, x)); return c * c * (3 - 2 * c) }
/** Turn a bone in world space so it points along `dir` (MPFB bones run along their local +Y). */
const _aq = new Quaternion(), _aw = new Quaternion(), _ap = new Quaternion(), _ad = new Vector3()
function aimWorld(b: Bone, dir: Vector3) {
  b.getWorldQuaternion(_aw)
  _ad.set(0, 1, 0).applyQuaternion(_aw).normalize()
  _aq.setFromUnitVectors(_ad, dir)
  _aw.premultiply(_aq)
  b.parent!.getWorldQuaternion(_ap).invert()
  b.quaternion.copy(_ap.multiply(_aw))
  b.updateMatrixWorld(true)
}
const EYE_LIMIT = (25 * Math.PI) / 180
const HEAD_LIMIT = (55 * Math.PI) / 180

/**
 * Chen Liang in the street. He paces the south pavement (Walk), stops and turns to you when you come
 * within 7 m (Idle), and plays Talk with jaw movement while one of his lines is on screen.
 * Head (up to 55°) and eyes (up to 25°) follow the camera on top of the animation; blinks every 2–6 s.
 * Later in the day (story.ts): rides in your rickshaw (Sit, borrowed from a street walker: same rig),
 * leaves at noon, speaks to the crowd outside Louza, goes to the gate, and is found by the gatepost.
 */
export default function ChenActor() {
  const gltf = useGLTF(`/models/chen.glb?v=${PEOPLE_V}`)
  // for its Sit clip: always the MPFB walker, whose rest pose is Chen's (the native models have their own bind pose)
  const sitter = useGLTF(`/models/people/jacket_a.glb?v=${PEOPLE_V}`)
  const { camera } = useThree()
  const root = useRef<Object3D>(null)

  const rig = useMemo(() => {
    const scene = gltf.scene
    const morphs: Mesh[] = []
    const eyes: { bone: Bone; rest: Quaternion; fwd: Vector3 }[] = []
    const arm: Record<string, Bone> = {}
    const limbs: Record<string, Bone> = {} // both arms and legs (hands on the thighs in the rickshaw seat)
    let head: Bone | null = null
    scene.traverse((o) => {
      const m = o as Mesh
      if (m.isMesh) {
        // tiny parts don't need to cast shadows (draw calls); everything receives them
        m.castShadow = !/high-poly|eyebrow|eyelash|Button|HairShell|teeth|tongue/i.test(m.name + (m.parent?.name ?? ''))
        m.receiveShadow = true
        m.frustumCulled = false
        if (m.morphTargetDictionary && 'blink_L' in m.morphTargetDictionary) morphs.push(m)
        const mat = m.material as MeshStandardMaterial
        if (mat.alphaTest > 0) mat.alphaToCoverage = true
      }
      const b = o as Bone
      if (b.isBone && (b.name === 'eye_L' || b.name === 'eye_R')) eyes.push({ bone: b, rest: b.quaternion.clone(), fwd: new Vector3(0, 1, 0).applyQuaternion(b.quaternion).normalize() })
      if (b.isBone && b.name === 'head') head = b
      if (b.isBone && ['upperarm_r', 'lowerarm_r', 'hand_r', 'upperarm_l', 'spine_02', 'spine_03'].includes(b.name)) arm[b.name] = b
      if (b.isBone && /^(upperarm|lowerarm|hand|thigh|calf)_[lr]$/.test(b.name)) limbs[b.name] = b
    })
    // a stack of printed sheets in his right hand, shown while he hands them out (Lyle's morning): printed, the top one fanned
    // a little off the rest (plain white, the stack read as a blank white box in his hand: Jenny)
    const paper = new MeshStandardMaterial({ color: '#ece5d2', roughness: 0.9 })
    const printed = new MeshStandardMaterial({ map: handbillTexture(), roughness: 0.9 })
    const sheets = new Mesh(new BoxGeometry(0.15, 0.014, 0.21), [paper, paper, printed, printed, paper, paper])
    const top = new Mesh(new BoxGeometry(0.15, 0.002, 0.21), [paper, paper, printed, printed, paper, paper])
    top.position.set(0.012, 0.009, -0.01); top.rotation.y = 0.12; top.castShadow = true; sheets.add(top)
    sheets.position.set(0, 0.09, 0.03); sheets.rotation.set(0, 0, Math.PI / 2); sheets.visible = false; sheets.castShadow = true
    arm.hand_r?.add(sheets)
    // wounded (by the gate pier): a white handkerchief pressed to the left shoulder, a dark stain on it. No blood on him:
    // the cloth says what the pose alone did not (Jenny: "看不懂这两个人在干啥")
    const rag = new Mesh(new SphereGeometry(0.05, 12, 8), new MeshStandardMaterial({ color: '#e9e3d6', roughness: 0.95 }))
    // a wad of cloth on the wound itself, at the left shoulder, blood soaked through on its front (Story/'down' places the stain
    // each frame); his right hand presses on it. In his palm it read as a hurt hand (Jenny: "chenliang是手上受伤了吗")
    rag.scale.set(1.45, 1.15, 1.45); rag.position.set(0, 0.035, 0); rag.visible = false; rag.castShadow = true
    const blot = new Mesh(new SphereGeometry(0.05, 12, 8), new MeshStandardMaterial({ color: '#6a1712', roughness: 0.55 }))
    blot.scale.set(0.42, 0.38, 0.42); rag.add(blot)
    arm.upperarm_l?.add(rag)
    // Zhou's morning: "He hurries to your rickshaw with a cloth bundle": in his left hand at his side until he sits on it
    const bundle = new Mesh(new BoxGeometry(0.2, 0.07, 0.27), new MeshStandardMaterial({ color: '#33405a', roughness: 0.95 }))
    bundle.position.set(0.0, 0.1, 0.06); bundle.rotation.set(0, 0, Math.PI / 2); bundle.castShadow = true; bundle.visible = false
    scene.getObjectByName('hand_l')?.add(bundle)
    const mixer = new AnimationMixer(scene)
    const actions: Record<string, AnimationAction> = {}
    for (const clip of [...gltf.animations, ...sitClip(sitter, gltf)]) {
      const a = mixer.clipAction(clip)
      a.setLoop(LoopRepeat, Infinity)
      actions[clip.name] = a
    }
    return { scene, morphs, eyes, head: head as Bone | null, mixer, actions, arm, limbs, sheets, rag, bundle, pelvis: scene.getObjectByName('pelvis') ?? null }
  }, [gltf, sitter])

  const current = useRef<string>('')
  const play = (name: string, fade = 0.3) => {
    if (current.current === name) return
    const next = rig.actions[name]
    const prev = rig.actions[current.current]
    next.reset().setEffectiveWeight(1).fadeIn(fade).play()
    prev?.fadeOut(fade)
    current.current = name
  }
  useEffect(() => { play('Walk', 0) }, [])

  const blink = useRef({ next: 1.5, t: -1 })
  const target = useRef(PACE.a)
  const tmp = useMemo(() => ({ v: new Vector3(), p: new Vector3(), d: new Vector3(), e: new Vector3(), q: new Quaternion(), q2: new Quaternion(), qw: new Quaternion(), fwd: new Vector3(), id: new Quaternion() }), [])
  const board = useRef({ side: 0 as number, t: -1, from: new Vector3() }) // climbing into your rickshaw
  const alight = useRef({ side: 0 as number, t: -1 }) // and getting down out of it
  const leaving = useRef(false)
  const look = useRef({ head: 0, eyes: 0 }) // eased weights, so attention never snaps on or off (review B3)

  useFrame(({ clock }, rawDt) => {
    const dt = Math.min(rawDt, 0.05)
    const t = clock.elapsedTime
    const toPlayer = tmp.v.set(fp.pos.x - chen.pos.x, 0, fp.pos.z - chen.pos.z)
    const dist = toPlayer.length()

    // --- behaviour
    if (chen.state === 'pace' && dist < ATTEND_DIST) chen.state = 'attend'
    else if (chen.state === 'attend' && dist > RELEASE_DIST) chen.state = 'pace'
    let wantYaw = chen.yaw
    if (chen.state !== 'board') { board.current.side = 0; board.current.t = -1 }
    if (chen.state !== 'alight') alight.current.t = -1
    if (chen.state !== 'leave') leaving.current = false
    rig.scene.visible = chen.state !== 'gone'
    if (chen.state === 'gone') { chen.pos.set(999, 0, 999); return }
    if (chen.state === 'ride') { // in your rickshaw's seat
      chen.pos.copy(story.cart.seat); chen.yaw = wantYaw = story.cart.seatYaw
      play('Sit', 0.2)
    } else if (chen.state === 'board') { // hurrying to your rickshaw (you are between its shafts), up onto the footboard and into the seat
      // in the cart's own frame: forward f, right r; the seat 1.65 m behind the hitch, the footboard ~1 m, the wheels at ±0.52
      const sy = story.cart.seatYaw, S = story.cart.seat
      const fx = Math.sin(sy), fz = Math.cos(sy), rx = Math.cos(sy), rz = -Math.sin(sy)
      const B = board.current
      if (B.side === 0) B.side = (chen.pos.x - S.x) * rx + (chen.pos.z - S.z) * rz >= 0 ? 1 : -1 // the side he is on
      const side = tmp.p.set(S.x + fx * 0.8 + rx * 0.58 * B.side, groundY(S.z), S.z + fz * 0.8 + rz * 0.58 * B.side) // just ahead of the wheel
      const foot = tmp.e.set(S.x + fx * 0.65, 0.45, S.z + fz * 0.65) // on the footboard
      const walk = rig.actions.Walk
      if (B.t < 0) {
        const to = tmp.d.set(side.x - chen.pos.x, 0, side.z - chen.pos.z)
        if (to.length() > 0.12) {
          wantYaw = Math.atan2(to.x, to.z); play('Walk', 0.2)
          if (walk) walk.timeScale = 1.6
          const len = to.length()
          chen.pos.addScaledVector(to.normalize(), Math.min(len, WALK_SPEED * 1.6 * dt))
          chen.pos.y = groundY(chen.pos.z)
        } else { B.t = 0; if (walk) walk.timeScale = 1; B.from.copy(chen.pos) }
      }
      if (B.t >= 0) { // a step up onto the board (0.45 s), then he turns and sits back into the seat (0.8 s)
        B.t += dt
        if (B.t < 0.45) {
          const u = ease(B.t / 0.45)
          chen.pos.lerpVectors(B.from, foot, u); chen.pos.y = B.from.y + (foot.y - B.from.y) * Math.sin((u * Math.PI) / 2)
          wantYaw = Math.atan2(-fx, -fz); play('Idle', 0.25)
        } else {
          const u = ease((B.t - 0.45) / 0.8)
          chen.pos.lerpVectors(foot, S, u)
          wantYaw = sy; chen.yaw += Math.atan2(Math.sin(sy - chen.yaw), Math.cos(sy - chen.yaw)) * Math.min(1, dt * 6)
          play('Sit', 0.55)
          if (u >= 1) chen.state = 'ride'
        }
      }
    } else if (chen.state === 'alight') { // "Stop. Get down.": the climb in, backwards: up out of the seat onto the footboard
      // (0.8 s), then down to the road beside the wheel on your side (0.45 s); then he stands there, or walks off (chen.next)
      const sy = story.cart.seatYaw, S = story.cart.seat
      const fx = Math.sin(sy), fz = Math.cos(sy), rx = Math.cos(sy), rz = -Math.sin(sy)
      const A = alight.current
      if (A.t < 0) { A.t = 0; A.side = (fp.pos.x - S.x) * rx + (fp.pos.z - S.z) * rz >= 0 ? 1 : -1 }
      A.t += dt
      const foot = tmp.e.set(S.x + fx * 0.65, 0.45, S.z + fz * 0.65)
      const side = tmp.p.set(S.x + fx * 0.8 + rx * 0.58 * A.side, 0, S.z + fz * 0.8 + rz * 0.58 * A.side); side.y = groundY(side.z)
      if (A.t < 0.8) {
        chen.pos.lerpVectors(S, foot, ease(A.t / 0.8)); wantYaw = sy; play('Idle', 0.4)
      } else if (A.t < 1.25) {
        const u = ease((A.t - 0.8) / 0.45)
        chen.pos.lerpVectors(foot, side, u); chen.pos.y = foot.y + (side.y - foot.y) * Math.sin((u * Math.PI) / 2)
        wantYaw = Math.atan2(side.x - foot.x, side.z - foot.z); play('Idle', 0.25)
      } else { chen.state = chen.next; chen.next = 'talk'; A.t = -1 }
    } else if (chen.state === 'leave') { // walks off without looking back, and is gone once he is well away
      if (!leaving.current) { // along the pavement on the side of the rickshaw he got down on (not through it), west into the crowd
        leaving.current = true
        chen.leaveTo.set(chen.pos.x - 7, 0, (chen.pos.z >= story.cart.seat.z ? 1 : -1) * 6.4)
      }
      const to = tmp.d.set(chen.leaveTo.x - chen.pos.x, 0, chen.leaveTo.z - chen.pos.z)
      if (to.length() > 0.2 && dist < 16) {
        wantYaw = Math.atan2(to.x, to.z); play('Walk', 0.25)
        chen.pos.addScaledVector(to.normalize(), Math.min(to.length(), WALK_SPEED * dt)); chen.pos.y = groundY(chen.pos.z)
      } else chen.state = 'gone'
    } else if (chen.state === 'hand') { // Lyle's morning: handing out his leaflets across the road
      chen.pos.set(LEAFLETER.x, 0.12, LEAFLETER.z); wantYaw = LEAFLETER.yaw
      play('Talk')
    } else if (chen.state === 'speak') { // on the pavement, to the crowd (south); on Bhag's day between the crowd and the line, turned toward it
      chen.pos.set(SPEAK.x, 0.12, SPEAK.z); wantYaw = story.as === 'bhag' ? -2.2 : 0.25
      play(chen.talking ? 'Talk' : 'Idle')
    } else if (chen.state === 'go') { // to the gate
      const to = tmp.d.set(GATE.x + 2.2 - chen.pos.x, 0, GATE.z + 1.3 - chen.pos.z) // to the east end of the line
      if (to.length() > 0.2) { wantYaw = Math.atan2(to.x, to.z); play('Walk'); chen.pos.addScaledVector(to.normalize(), WALK_SPEED * dt) }
      else { wantYaw = Math.PI; play('Idle') }
    } else if (chen.state === 'hurt') { // hit: a slow, stumbling walk to the gatepost, then down onto its plinth
      const to = tmp.d.set(GATEPOST.x - chen.pos.x, 0, GATEPOST.z - chen.pos.z)
      chen.pos.y = 0.12
      if (to.length() > 0.08) { wantYaw = Math.atan2(to.x, to.z); play('Walk', 0.3); chen.pos.addScaledVector(to.normalize(), Math.min(to.length(), HURT_SPEED * dt)) }
      else chen.state = 'down'
    } else if (chen.state === 'carried') { // up off the plinth, and walked away east between two classmates (Story walks them beside him)
      const to = tmp.d.set(chen.leaveTo.x - chen.pos.x, 0, chen.leaveTo.z - chen.pos.z)
      const gy = groundY(chen.pos.z)
      chen.pos.y += (gy - chen.pos.y) * Math.min(1, dt * 4)
      if (to.length() > 0.2) { wantYaw = Math.atan2(to.x, to.z); play('Walk', 0.5); chen.pos.addScaledVector(to.normalize(), Math.min(to.length(), HURT_SPEED * dt)) }
      else chen.state = 'gone'
    } else if (chen.state === 'down') { // on the plinth of the gatepost, facing the road
      wantYaw = 0.7
      chen.pos.y += (0.37 - chen.pos.y) * Math.min(1, dt * 3) // eased up as he sits, not popped. The Sit clip puts his hips 0.26 m above his root (measured); the plinth's top is at 0.54, so this sits him on it (at 0.12 he was sunk in it to the waist)
      play('Sit', 0.6)
    } else if (chen.state === 'pace') {
      const to = tmp.d.subVectors(target.current, chen.pos)
      if (to.length() < 0.15) target.current = target.current === PACE.a ? PACE.b : PACE.a
      wantYaw = Math.atan2(to.x, to.z)
      const facing = Math.abs(Math.atan2(Math.sin(wantYaw - chen.yaw), Math.cos(wantYaw - chen.yaw))) < 0.35
      if (facing) {
        play('Walk')
        chen.pos.addScaledVector(to.normalize(), WALK_SPEED * dt)
      } else play('Idle')
    } else {
      wantYaw = Math.atan2(toPlayer.x, toPlayer.z)
      play(chen.talking ? 'Talk' : 'Idle')
    }
    if (chen.state === 'ride') chen.yaw = wantYaw
    if (rig.actions.Walk && chen.state !== 'board') rig.actions.Walk.timeScale = chen.state === 'hurt' || chen.state === 'carried' ? HURT_SPEED / WALK_SPEED : 1 // (boarding sets its own hurry)
    const dy = Math.atan2(Math.sin(wantYaw - chen.yaw), Math.cos(wantYaw - chen.yaw))
    chen.yaw += Math.sign(dy) * Math.min(Math.abs(dy), 1.2 * dt) // slow body turn; the head leads (review B4)
    if (root.current) {
      root.current.position.copy(chen.pos)
      root.current.rotation.y = chen.yaw
    }

    // --- animation, then the head and eyes on top of it
    rig.mixer.update(dt)
    rig.scene.updateMatrixWorld(true)
    // In the rickshaw his hips go where the seat is, whatever the borrowed Sit clip does (Jenny, twice: he sank into the
    // cushion, then floated above it on the live site): measure the pelvis and move the whole figure so it rests 0.26 m
    // above the seat point (the cushion top +9 cm). Every frame from scratch (the root is reset to chen.pos above).
    if (chen.state === 'ride' && rig.pelvis && root.current) {
      rig.pelvis.getWorldPosition(tmp.p)
      const err = story.cart.seat.y + 0.26 - tmp.p.y
      if (import.meta.env.DEV && Math.abs(err) > 0.15) console.warn('[chen] seat correction', err.toFixed(2))
      root.current.position.y += err
      root.current.updateMatrixWorld(true)
      // hands on the thighs: the borrowed Sit clip put one palm into his thigh and left the other in the air (Jenny):
      // a two-bone reach for each arm, the wrist to the top of its thigh halfway to the knee, the hand laid along it
      for (const sd of (story.escape ? ['l'] : ['l', 'r']) as ('l' | 'r')[]) { // (after the firing his right hand is on his shoulder)
        const up = rig.limbs[`upperarm_${sd}`], lo = rig.limbs[`lowerarm_${sd}`], hand = rig.limbs[`hand_${sd}`], th = rig.limbs[`thigh_${sd}`], kn = rig.limbs[`calf_${sd}`]
        if (!up || !lo || !hand || !th || !kn) continue
        const S = up.getWorldPosition(new Vector3()), E0 = lo.getWorldPosition(new Vector3()), H0 = hand.getWorldPosition(new Vector3())
        const hip = th.getWorldPosition(new Vector3()), knee = kn.getWorldPosition(new Vector3())
        const lu = S.distanceTo(E0), lf = E0.distanceTo(H0)
        const T = hip.clone().lerp(knee, 0.55).add(new Vector3(0, 0.15, 0)) // on top of the thigh, the wrist clear of the cloth (at +0.10 the hand sank into the thigh and only fingertips showed: Jenny)
        const st = T.clone().sub(S), dd = Math.min(st.length(), lu + lf - 1e-3), u = st.clone().normalize()
        const a2 = (lu * lu - lf * lf + dd * dd) / (2 * dd), hh = Math.sqrt(Math.max(0, lu * lu - a2 * a2))
        const side = new Vector3(Math.cos(chen.yaw), 0, -Math.sin(chen.yaw)).multiplyScalar(sd === 'l' ? 1 : -1) // his own left is +x at yaw 0
        const back = new Vector3(-Math.sin(chen.yaw), 0, -Math.cos(chen.yaw))
        const pole0 = back.clone().multiplyScalar(0.8).add(side.multiplyScalar(0.6)).add(new Vector3(0, -0.3, 0))
        const pole = pole0.addScaledVector(u, -pole0.dot(u)).normalize() // the elbow back and a little out
        const E = S.clone().addScaledVector(u, a2).addScaledVector(pole, hh)
        aimWorld(up, E.clone().sub(S).normalize())
        aimWorld(lo, T.clone().sub(E).normalize())
        aimWorld(hand, knee.clone().sub(hip).normalize().add(new Vector3(0, -0.06, 0)).normalize()) // fingers along the thigh, over its top
      }
    }
    rig.sheets.visible = chen.state === 'hand'
    if (chen.state === 'hand' && chen.offering) { // every few seconds the arm comes up and forward, holding a sheet out (from the line on)
      const ph = (t % 4.6) / 4.6
      const w = Math.sin(Math.PI * Math.min(1, Math.max(0, (ph - 0.08) / 0.5))) ** 2
      tmp.fwd.set(Math.sin(chen.yaw), 0, Math.cos(chen.yaw))
      for (const [name, deg] of [['upperarm_r', 58], ['lowerarm_r', 22]] as const) {
        const b = rig.arm[name]
        if (!b || w < 1e-3) continue
        b.getWorldQuaternion(tmp.qw)
        tmp.d.set(0, -1, 0)
        tmp.p.copy(tmp.d).multiplyScalar(Math.cos((deg * w * Math.PI) / 180)).addScaledVector(tmp.fwd, Math.sin((deg * w * Math.PI) / 180)).normalize()
        tmp.q.setFromUnitVectors(tmp.d, tmp.p) // world-space swing from hanging down toward his front
        tmp.qw.premultiply(tmp.q)
        b.parent!.getWorldQuaternion(tmp.q2).invert()
        b.quaternion.copy(tmp.q2.multiply(tmp.qw))
        b.updateMatrixWorld(true)
      }
    }
    rig.bundle.visible = story.as === 'zhou' && story.stage === 'morning' && (chen.state === 'pace' || chen.state === 'attend' || chen.state === 'talk' || (chen.state === 'board' && board.current.t < 0.45))
    const hurtRide = chen.state === 'ride' && story.escape // carried off in your rickshaw after the firing, still holding his shoulder
    rig.rag.visible = chen.state === 'down' || chen.state === 'carried' || hurtRide
    if (chen.state === 'down' || chen.state === 'carried' || hurtRide) { // shot in the shoulder: hunched over it, head down, the right hand pressed to the left shoulder
      const F = tmp.fwd.set(Math.sin(chen.yaw), 0, Math.cos(chen.yaw))
      const aim = (b: Bone | undefined, dir: Vector3) => {
        if (!b) return
        b.getWorldQuaternion(tmp.qw)
        tmp.d.set(0, 1, 0).applyQuaternion(tmp.qw).normalize() // MPFB bones run along their +Y
        tmp.q.setFromUnitVectors(tmp.d, dir)
        tmp.qw.premultiply(tmp.q)
        b.parent!.getWorldQuaternion(tmp.q2).invert()
        b.quaternion.copy(tmp.q2.multiply(tmp.qw))
        b.updateMatrixWorld(true)
      }
      aim(rig.arm.spine_03, tmp.p.set(0, 1, 0).addScaledVector(F, 0.36).normalize()) // hunched forward over the wound
      // two-bone reach: the hand onto the front of the left shoulder, the elbow down and in front
      const S = rig.arm.upperarm_r.getWorldPosition(new Vector3()), E0 = rig.arm.lowerarm_r.getWorldPosition(new Vector3()), H0 = rig.arm.hand_r.getWorldPosition(new Vector3())
      const lu = S.distanceTo(E0), lf = E0.distanceTo(H0)
      const T = rig.arm.upperarm_l.getWorldPosition(new Vector3()).addScaledVector(F, 0.07).add(new Vector3(0, -0.03, 0))
      const st = T.clone().sub(S), dd = Math.min(st.length(), lu + lf - 1e-3), u = st.clone().normalize()
      const a = (lu * lu - lf * lf + dd * dd) / (2 * dd), hgt = Math.sqrt(Math.max(0, lu * lu - a * a))
      const pole = new Vector3(0, -1, 0).addScaledVector(F, 0.8).addScaledVector(u, -new Vector3(0, -1, 0).addScaledVector(F, 0.8).dot(u)).normalize()
      const E = S.clone().addScaledVector(u, a).addScaledVector(pole, hgt)
      aim(rig.arm.upperarm_r, E.clone().sub(S).normalize())
      aim(rig.arm.lowerarm_r, T.clone().sub(E).normalize())
      // the stain on the front of the cloth, toward his chest and a little up (world-placed: the bone's own axes are not ours)
      const sh = rig.arm.upperarm_l.getWorldPosition(new Vector3())
      const blot = rig.rag.children[0]
      if (blot) { rig.rag.updateMatrixWorld(true); blot.position.copy(rig.rag.worldToLocal(sh.clone().addScaledVector(F, 0.06).add(new Vector3(0, 0.02, 0)))) }
      { // where his brother's hand goes: the outside of his left upper arm, below the wound (Jenny: from behind him it read wrong)
        const ua = rig.limbs.upperarm_l, la = rig.limbs.lowerarm_l
        if (ua && la) ua.getWorldPosition(chen.back).lerp(la.getWorldPosition(tmp.p), 0.45).add(tmp.p.set(Math.cos(chen.yaw), 0, -Math.sin(chen.yaw)).multiplyScalar(0.05))
        else rig.arm.spine_03.getWorldPosition(chen.back)
      }
    } else chen.back.set(999, 0, 999)
    if ((chen.state === 'down' || chen.state === 'carried' || hurtRide) && rig.head) { // head bowed, eyes on the ground in front
      rig.head.getWorldQuaternion(tmp.qw)
      tmp.d.set(0, 1, 0).applyQuaternion(tmp.qw).normalize()
      tmp.p.set(0, 1, 0).addScaledVector(tmp.fwd.set(Math.sin(chen.yaw), 0, Math.cos(chen.yaw)), 0.55).normalize()
      tmp.q.setFromUnitVectors(tmp.d, tmp.p)
      tmp.qw.premultiply(tmp.q)
      rig.head.parent!.getWorldQuaternion(tmp.q2).invert()
      rig.head.quaternion.copy(tmp.q2.multiply(tmp.qw))
      rig.head.updateMatrixWorld(true)
    }
    // (on Bhag's day he also looks at you while he speaks: "He sees you in the line. He does not stop speaking.")
    const attentive = chen.state === 'attend' || chen.state === 'talk' || chen.state === 'ride' || (chen.state === 'speak' && story.as === 'bhag')
    const L = look.current
    L.head += ((attentive ? 1 : 0) - L.head) * Math.min(1, dt * 3)
    L.eyes += ((attentive ? 1 : 0) - L.eyes) * Math.min(1, dt * 5)
    if (rig.head && L.head > 0.01) {
      rig.head.getWorldPosition(tmp.p)
      tmp.d.copy(camera.position).sub(tmp.p).normalize()
      tmp.fwd.set(Math.sin(chen.yaw), 0, Math.cos(chen.yaw))
      const a = tmp.fwd.angleTo(tmp.d)
      if (a > HEAD_LIMIT) tmp.d.lerp(tmp.fwd, 1 - HEAD_LIMIT / a).normalize()
      tmp.q.setFromUnitVectors(tmp.fwd, tmp.d) // world-space turn from his facing to you
      tmp.q.slerp(tmp.id, 1 - 0.7 * L.head)  // the eyes do the last part; eased in and out
      rig.head.getWorldQuaternion(tmp.qw)
      tmp.qw.premultiply(tmp.q)
      rig.head.parent!.getWorldQuaternion(tmp.q2).invert()
      rig.head.quaternion.copy(tmp.q2.multiply(tmp.qw))
      rig.head.updateMatrixWorld(true)
    }
    for (const e of rig.eyes) {
      const parent = e.bone.parent!
      e.bone.getWorldPosition(tmp.p)
      tmp.d.copy(camera.position).sub(tmp.p).normalize()
      parent.getWorldQuaternion(tmp.q).invert()
      tmp.d.applyQuaternion(tmp.q)
      const ang = e.fwd.angleTo(tmp.d)
      if (ang > EYE_LIMIT) tmp.d.lerp(e.fwd, 1 - EYE_LIMIT / ang).normalize()
      tmp.q2.setFromUnitVectors(e.fwd, tmp.d).slerp(tmp.id, 1 - L.eyes)
      e.bone.quaternion.copy(tmp.q2).multiply(e.rest)
    }

    // --- face: blinks, and the jaw while he speaks
    const b = blink.current
    if (b.t < 0 && t > b.next) b.t = 0
    let w = 0
    if (b.t >= 0) {
      b.t += dt
      w = b.t < 0.06 ? b.t / 0.06 : Math.max(0, 1 - (b.t - 0.06) / 0.09)
      if (b.t > 0.15) { b.t = -1; b.next = t + 2 + Math.random() * 4 }
    }
    const jaw = chen.talking ? Math.max(0, Math.sin(t * 13) * 0.5 + Math.sin(t * 7.3) * 0.3 + 0.1) * 0.55 : 0
    for (const m of rig.morphs) {
      const d = m.morphTargetDictionary!, inf = m.morphTargetInfluences!
      inf[d.blink_L] = w
      inf[d.blink_R] = w
      if (d.jaw !== undefined) inf[d.jaw] += (jaw - inf[d.jaw]) * Math.min(1, dt * 18)
    }
  })

  return <group ref={root} userData={{ part: 'chen' }}><primitive object={rig.scene} /></group>
}

useGLTF.preload(`/models/chen.glb?v=${PEOPLE_V}`)

/** The students' handbill as printed (the same text as on Mr. Wu's shutter): vertical columns, right to left, the title in red. */
function handbillTexture() {
  const c = document.createElement('canvas')
  c.width = 300; c.height = 420
  const g = c.getContext('2d')!
  g.fillStyle = '#efe7d2'; g.fillRect(0, 0, 300, 420)
  g.strokeStyle = '#8a2a20'; g.lineWidth = 6; g.strokeRect(10, 10, 280, 400)
  const cols = [...HANDBILL.cols, HANDBILL.printer]
  const colW = 260 / cols.length
  g.textAlign = 'center'; g.textBaseline = 'top'
  cols.forEach((col, i) => {
    const chars = [...col.replace(/　/g, ' ')]
    const size = Math.min(i === 0 ? 30 : 22, Math.floor(372 / chars.length) - 2, Math.floor(colW * 0.86))
    g.font = `${i === 0 ? 'bold ' : ''}${size}px "Songti TC", "Songti SC", "STSong", serif`
    g.fillStyle = i === 0 ? '#8a2a20' : '#1d1813'
    const x = 280 - colW * (i + 0.5)
    chars.forEach((ch, k) => { if (ch !== ' ') g.fillText(ch, x, 24 + k * (size + 2)) })
  })
  const t = new CanvasTexture(c)
  t.colorSpace = SRGBColorSpace
  return t
}
