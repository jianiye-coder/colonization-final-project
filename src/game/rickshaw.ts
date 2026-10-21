import { BoxGeometry, CapsuleGeometry, CylinderGeometry, DoubleSide, MeshStandardMaterial, TorusGeometry } from 'three'
import { between, type Part, type V3 } from './geo'
import { armParts, cached, headParts, hatParts, torsoParts } from './people'

/**
 * Rickshaw, cart behind the puller (origin at the puller's feet, facing +z).
 * Reads by its pram-hood silhouette, two big spoked wheels and shafts that rise
 * to the puller's hands at hip height. Optional seated passenger (bowler, coat):
 * the class relation the game is about, readable at a glance.
 */
const HANDS_Y = 0.91, HANDS_Z = 0.3 // where the leaning puller's hands end up
const WOOD = '#4a3322', DARK = '#1f1b18', HOOD = '#2a2824', WHEEL = '#1d1915', BRASS = '#8a7346'

function cartParts(): Part[] {
  const cz = -1.75
  const parts: Part[] = []
  for (const sx of [-1, 1]) {
    // wheel: rim, hub and two crossed spokes
    parts.push({ g: new TorusGeometry(0.56, 0.032, 6, 22), color: WHEEL, p: [sx * 0.52, 0.58, cz], r: [0, Math.PI / 2, 0] })
    parts.push({ g: new CylinderGeometry(0.06, 0.06, 0.1, 10), color: BRASS, p: [sx * 0.52, 0.58, cz], r: [0, 0, Math.PI / 2] })
    for (const a of [0.4, 0.4 + Math.PI / 2]) parts.push({ g: new BoxGeometry(0.025, 1.1, 0.025), color: WHEEL, p: [sx * 0.52, 0.58, cz], r: [a, 0, 0] })
    // shaft from the cart to the hands
    parts.push(between(new CylinderGeometry(0.024, 0.024, 1, 6), [sx * 0.3, 0.7, cz + 0.5], [sx * 0.3, HANDS_Y, HANDS_Z], WOOD, [1, Math.hypot(HANDS_Z - cz - 0.5, HANDS_Y - 0.7), 1]))
  }
  parts.push({ g: new CylinderGeometry(0.03, 0.03, 1.08, 8), color: DARK, p: [0, 0.58, cz], r: [0, 0, Math.PI / 2] }) // axle
  parts.push({ g: new BoxGeometry(0.78, 0.13, 0.62), color: WOOD, p: [0, 0.98, cz - 0.08], r: [-0.14, 0, 0] }) // seat (tilted back ~8°)
  parts.push({ g: new BoxGeometry(0.7, 0.04, 0.42), color: WOOD, p: [0, 0.62, cz + 0.45], r: [-0.14, 0, 0] }) // footboard
  parts.push({ g: new BoxGeometry(0.8, 0.62, 0.06), color: DARK, p: [0, 1.3, cz - 0.42], r: [-0.3, 0, 0] }) // backrest
  // pram hood: an open half-cylinder over the seat
  parts.push({ g: new CylinderGeometry(0.46, 0.46, 0.86, 14, 1, true, 0.35, 2.5), color: HOOD, p: [0, 1.42, cz - 0.28], r: [0, 0, Math.PI / 2] })
  return parts
}

function passengerParts(): Part[] {
  const coat = '#3b3a42', skin = '#e8c8a8', dy = 0.34, dz = -1.86
  const shift = (ps: Part[]) => ps.map((p) => ({ ...p, p: [(p.p ?? [0, 0, 0])[0], (p.p ?? [0, 0, 0])[1] + dy, (p.p ?? [0, 0, 0])[2] + dz] as V3 }))
  const upper = shift([...torsoParts('coat', coat).slice(0, 1), ...armParts('down', -1, coat, skin), ...armParts('down', 1, coat, skin), ...headParts(skin), ...hatParts('bowler', '#1e1c20')])
  // thighs forward along the seat, shins down to the footboard
  const legs: Part[] = [-1, 1].flatMap((sx) => [
    between(new CapsuleGeometry(0.065, 0.36, 4, 8), [sx * 0.09, 1.12, dz + 0.02], [sx * 0.1, 1.08, dz + 0.48], '#2f2e35'),
    between(new CapsuleGeometry(0.06, 0.36, 4, 8), [sx * 0.1, 1.08, dz + 0.5], [sx * 0.1, 0.68, dz + 0.62], '#2f2e35'),
  ])
  return [...upper, ...legs]
}

export const rickshawGeo = (occupied = false) => cached(`rickshaw:${occupied}`, () => [...cartParts(), ...(occupied ? passengerParts() : [])])
export const rickshawMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.8, side: DoubleSide })
