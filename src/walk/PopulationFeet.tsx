import { Matrix4, Quaternion, Vector3, type Bone, type Object3D } from 'three'

/**
 * Foot locking for the street crowd (what games do on top of a locomotion clip): while the clip says a foot
 * is planted, the foot is held in the frame the walker had when it landed, carried back by the clip's own
 * ground motion (so the heel rocker and the toe roll stay as captured), and a two-bone IK (thigh, calf) bends
 * the leg to keep it there. While the heel is down the foot also keeps the heading it landed with; once the
 * heel lifts it pivots on the pinned ball and eases round to the body's heading (a person turning steps round
 * on the ball of the foot, the heel swings). On a straight walk at the speed-matched timeScale that is exactly
 * where the clip already puts the foot (the IK does nothing); it matters when the walker turns (the root
 * rotates while the clip plays), slows, stops or edges sideways. A pin that strays too far (the body has
 * turned or moved on) is released and the foot steps to where the clip wants it, with a lift.
 *
 * Contacts come from the GLB extras (`walks`: per clip, a "0"/"1" string per frame, people_build.py).
 */

const MAX_PULL = 0.14 // m: beyond this the pin lets go and the foot steps
const STEP_T = 0.22 // s: a released foot's step to its clip position
const STEP_LIFT = 0.05 // m
const RELEASE_T = 0.16 // s: at lift-off the pin's offset from the clip fades out over this (no pop)
const HEEL_UP = 0.015 // m: the ankle this far above its lowest in the stance = the heel has lifted
const PIVOT_T = 0.18 // s: after the heel lifts, the foot turns from its landing heading to the body's over this
const HOLD_MAX = (25 * Math.PI) / 180 // the knee keeps the body's heading, so past this the held foot would twist
// against the shin: the foot then pivots on its ball (as if the heel had lifted) and comes round

type Leg = {
  thigh: Bone; calf: Bone; foot: Bone; ball: Bone
  planted: boolean; frame: Matrix4; s: number; pin: Vector3 // ankle pin: the touch-down frame, carried by the clip's ground
  qPlant: Quaternion; onBall: boolean; minY: number; ballPin: Vector3; hold: number // heading hold, ball pivot
  target: Vector3; rot: Quaternion // what was applied this frame (ankle position, extra foot rotation)
  step: number; from: Vector3; qFrom: Quaternion // a step after a release
  off: Vector3; qOff: Quaternion; fade: number // the offset carried into the swing at lift-off
  saved: Quaternion[]; flex: number
}
export type Feet = { legs: Leg[]; active: boolean }

const vA = new Vector3(), vB = new Vector3(), vC = new Vector3(), vT = new Vector3(), vT2 = new Vector3(), vAx = new Vector3(), vX = new Vector3(), vY = new Vector3()
const vBall = new Vector3(), vD = new Vector3()
const qW = new Quaternion(), qP = new Quaternion(), qD = new Quaternion(), qFoot = new Quaternion(), qNow = new Quaternion(), qc = new Quaternion(), qI = new Quaternion()
const rT = new Vector3(), rQ = new Quaternion()

export function makeFeet(model: Object3D): Feet | null {
  const bones: Record<string, Bone> = {}
  model.traverse((o) => { if ((o as Bone).isBone) bones[o.name] = o as Bone })
  const legs: Leg[] = []
  for (const s of ['l', 'r']) {
    const thigh = bones[`thigh_${s}`], calf = bones[`calf_${s}`], foot = bones[`foot_${s}`], ball = bones[`ball_${s}`]
    if (!thigh || !calf || !foot || !ball) return null
    legs.push({ thigh, calf, foot, ball, planted: false, frame: new Matrix4(), s: 0, pin: new Vector3(),
      qPlant: new Quaternion(), onBall: false, minY: 0, ballPin: new Vector3(), hold: 1, target: new Vector3(), rot: new Quaternion(),
      step: 1, from: new Vector3(), qFrom: new Quaternion(), off: new Vector3(), qOff: new Quaternion(), fade: 0,
      saved: [new Quaternion(), new Quaternion(), new Quaternion()], flex: 1 })
  }
  return { legs, active: false }
}

/** Put back the pose the mixer last sampled (call before mixer.update: three's PropertyMixer skips writing a value
 * that hasn't changed, so an IK edit would otherwise survive into the next frame and compound). */
export function restoreFeet(f: Feet) {
  if (!f.active) return
  for (const l of f.legs) { l.thigh.quaternion.copy(l.saved[0]); l.calf.quaternion.copy(l.saved[1]); l.foot.quaternion.copy(l.saved[2]) }
}

/** Forget the pins (the walker was culled, throttled or teleported): they re-plant from the clip. */
export function resetFeet(f: Feet) {
  restoreFeet(f)
  for (const l of f.legs) { l.planted = false; l.step = 1; l.fade = 0 }
  f.active = false
}

/** Rotate a bone by a world-space rotation q (about its own head). */
function rotateWorld(b: Bone, q: Quaternion) {
  b.getWorldQuaternion(qW)
  b.parent!.getWorldQuaternion(qP)
  b.quaternion.copy(qP.invert().multiply(q).multiply(qW))
  b.updateMatrixWorld(true)
}

/** Two-bone IK: bend thigh / calf so the ankle (foot bone head) reaches target, keeping the knee's bend plane;
 * the foot ends up with its animated world orientation turned by rot (world). */
function reach(l: Leg, target: Vector3, rot: Quaternion) {
  const t = rT.copy(target) // callers pass the module's scratch vectors, which this function reuses below
  const r = rQ.copy(rot)
  l.foot.getWorldQuaternion(qFoot)
  qFoot.premultiply(r)
  l.thigh.getWorldPosition(vA); l.calf.getWorldPosition(vB); l.foot.getWorldPosition(vC)
  const ab = vA.distanceTo(vB), bc = vB.distanceTo(vC)
  const at = Math.min(Math.max(vA.distanceTo(t), 1e-3), (ab + bc) * 0.9995)
  // the knee is a hinge about the calf's own x axis. Rotating knee->ankle about n = (knee->hip) x (knee->ankle)
  // by +θ opens the knee by θ; n is unstable when the leg is nearly straight, so use the hinge axis with the sign
  // n had the last time the knee was clearly bent (a straight knee then bends the way it bent before)
  vX.subVectors(vA, vB); vY.subVectors(vC, vB)
  vAx.crossVectors(vX, vY)
  l.calf.getWorldQuaternion(qP)
  vT2.set(1, 0, 0).applyQuaternion(qP)
  if (vAx.length() > 0.02 * ab * bc) l.flex = vAx.dot(vT2) >= 0 ? 1 : -1
  const kneeNow = vX.angleTo(vY)
  const kneeWant = Math.acos(Math.min(1, Math.max(-1, (ab * ab + bc * bc - at * at) / (2 * ab * bc))))
  qD.setFromAxisAngle(vT2, l.flex * (kneeWant - kneeNow))
  rotateWorld(l.calf, qD)
  // then swing the thigh so hip -> ankle points at the target
  l.foot.getWorldPosition(vC)
  vX.subVectors(vC, vA).normalize(); vY.subVectors(t, vA).normalize()
  qD.setFromUnitVectors(vX, vY)
  rotateWorld(l.thigh, qD)
  // the foot keeps its animated world orientation
  l.calf.getWorldQuaternion(qP)
  l.foot.quaternion.copy(qP.invert().multiply(qFoot))
  l.foot.updateMatrixWorld(true)
}

const mInv = new Matrix4(), vL = new Vector3()

/**
 * Apply after the mixer has sampled this frame's pose (and the root has been placed). contact[i] says whether
 * the clip plants leg i (0 left, 1 right) now; ground: how fast the clip's ground moves back under a planted
 * foot this frame, in model units per second (clip speed × timeScale × walk weight; 0 when standing).
 */
export function lockFeet(f: Feet, model: Object3D, contact: [boolean, boolean], dt: number, ground: number) {
  for (const l of f.legs) { l.saved[0].copy(l.thigh.quaternion); l.saved[1].copy(l.calf.quaternion); l.saved[2].copy(l.foot.quaternion) }
  // the root was moved / turned this frame after the last render: refresh from the scene root down, or the pin
  // frame would lag a frame behind (≈ speed × dt)
  model.updateWorldMatrix(true, true)
  mInv.copy(model.matrixWorld).invert()
  model.getWorldQuaternion(qNow)
  f.active = true
  for (let i = 0; i < 2; i++) {
    const l = f.legs[i]
    l.foot.getWorldPosition(vT) // where the clip puts the ankle now
    if (l.step < 1) {
      // stepping to the clip position after a release: ease (position and heading), with a little lift
      l.step = Math.min(1, l.step + dt / STEP_T)
      const k = l.step * l.step * (3 - 2 * l.step)
      vC.copy(l.from).lerp(vT, k)
      vC.y += STEP_LIFT * Math.sin(Math.PI * l.step)
      qc.slerpQuaternions(l.qFrom, qI, k)
      if (l.step < 1) reach(l, vC, qc)
      else if (contact[i]) plant(l, model, vT)
      continue
    }
    if (!contact[i]) {
      // lift-off: carry the pin's offset from the clip (position and heading) into the swing and fade it out
      if (l.planted) { l.planted = false; l.off.subVectors(l.target, vT); l.qOff.copy(l.rot); l.fade = 1 }
      if (l.fade > 0) {
        l.fade = Math.max(0, l.fade - dt / RELEASE_T)
        const k = l.fade * l.fade * (3 - 2 * l.fade)
        vC.copy(vT).addScaledVector(l.off, k)
        qc.slerpQuaternions(qI, l.qOff, k)
        reach(l, vC, qc)
      }
      continue
    }
    if (!l.planted) { plant(l, model, vT); continue }
    // the ankle as the clip has it, in the model's frame at touch-down, moved on by the clip's ground since
    l.s += ground * dt
    vL.copy(vT).applyMatrix4(mInv)
    vL.z += l.s
    l.pin.copy(vL).applyMatrix4(l.frame)
    // the heading the foot landed with, relative to the body now
    qD.copy(qNow).invert().premultiply(l.qPlant)
    l.minY = Math.min(l.minY, vT.y)
    l.ball.getWorldPosition(vBall)
    vD.subVectors(vBall, vT) // ankle -> ball, as animated
    if (!l.onBall && (vT.y > l.minY + HEEL_UP || 2 * Math.acos(Math.min(1, Math.abs(qD.w))) > HOLD_MAX)) {
      // the heel lifts: from here the foot pivots on its ball, wherever the held foot has its ball now
      l.onBall = true
      qc.copy(qD).slerp(qI, 1 - l.hold)
      l.ballPin.copy(vD).applyQuaternion(qc).add(l.pin)
    }
    if (l.onBall) {
      l.hold = Math.max(0, l.hold - dt / PIVOT_T)
      qc.copy(qI).slerp(qD, l.hold)
      l.target.copy(vD).applyQuaternion(qc).negate().add(l.ballPin)
    } else {
      qc.copy(qD)
      l.target.copy(l.pin)
    }
    l.rot.copy(qc)
    const other = f.legs[1 - i]
    if (vT.distanceTo(l.target) > MAX_PULL && other.step >= 1) {
      // the body has moved on (turned on the spot, settled into a stand): step, one foot at a time
      l.planted = false
      l.step = 0
      l.fade = 0
      l.from.copy(l.target)
      l.qFrom.copy(l.rot)
      reach(l, l.from, l.qFrom)
      continue
    }
    reach(l, l.target, l.rot)
  }
}

function plant(l: Leg, model: Object3D, ankle: Vector3) {
  l.planted = true
  l.fade = 0
  l.frame.copy(model.matrixWorld)
  model.getWorldQuaternion(l.qPlant)
  l.s = 0
  l.onBall = false
  l.hold = 1
  l.minY = ankle.y
  l.target.copy(ankle)
  l.rot.identity()
}
