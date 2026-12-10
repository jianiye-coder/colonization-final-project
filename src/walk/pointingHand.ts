import { Matrix4, Object3D, Quaternion, Vector3 } from 'three'

/** Orient Rowe's right hand from its knuckles so the palm faces the pavement throughout the sweep. */
export function pointingHand(model: Object3D) {
  const hand = model.getObjectByName('hand_r')!
  const finger = (name: string, joint: number) => model.getObjectByName(`${name}_0${joint}_r`)!
  const index = [1, 2, 3].map(n => finger('index', n))
  const curled = ['middle', 'ring', 'pinky'].flatMap(name => [1, 2, 3].map(n => finger(name, n)))
  const knuckles = index[0].position.clone().sub(finger('pinky', 1).position)
  const forward = finger('middle', 1).position.clone().normalize()
  const dorsal = forward.clone().cross(knuckles).normalize()
  const across = dorsal.clone().cross(forward).normalize()
  const basis = new Matrix4()
  const fromPalm = new Quaternion().setFromRotationMatrix(basis.makeBasis(across, dorsal, forward)).invert()
  const target = new Quaternion(), parent = new Quaternion()
  const bones = [hand, ...index, ...curled]
  const saved = bones.map(() => new Quaternion())
  let posed = false

  return {
    restore() {
      if (!posed) return
      bones.forEach((b, i) => b.quaternion.copy(saved[i]))
      posed = false
    },
    apply(dir: Vector3, weight: number) {
      bones.forEach((b, i) => saved[i].copy(b.quaternion))
      posed = true
      across.set(0, 1, 0).cross(dir).normalize()
      dorsal.crossVectors(dir, across)
      target.setFromRotationMatrix(basis.makeBasis(across, dorsal, dir)).multiply(fromPalm)
      hand.parent!.getWorldQuaternion(parent).invert()
      hand.quaternion.slerp(target.premultiply(parent), weight)
      for (const b of index) {
        b.getWorldQuaternion(target)
        forward.set(0, 1, 0).applyQuaternion(target)
        target.premultiply(parent.setFromUnitVectors(forward, dir))
        b.parent!.getWorldQuaternion(parent).invert()
        b.quaternion.slerp(target.premultiply(parent), weight)
      }
      for (const b of curled) b.rotateX(0.50 * weight)
    },
  }
}
