import { Vector3, type Object3D } from 'three'

/** Bhag Singh's eye height (WalkPage sets fp.eye to it on his day): the men in the line at the gate stand as tall as he does. */
export const LINE_EYE = 1.62

/**
 * The uniform scale that puts a street rig's eyes `eye` metres above its feet. Read off the rest pose, so call it
 * before any clip has been applied. The MPFB models differ a lot: the Sikh constable's eyes are at 2.02 m, the
 * Chinese constable's at 1.57 m.
 */
export function eyeScale(model: Object3D, eye: number) {
  model.updateMatrixWorld(true)
  const p = new Vector3()
  const e = model.getObjectByName('eye_L'), h = model.getObjectByName('head')
  if (e) e.getWorldPosition(p)
  else if (h) { h.getWorldPosition(p); p.y += 0.045 } // the head joint is ~4.5 cm below the eyes (chen.glb)
  else return 1
  return p.y > 0.5 ? eye / p.y : 1
}
