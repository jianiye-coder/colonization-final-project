import { CapsuleGeometry, ConeGeometry, CylinderGeometry, LatheGeometry, SphereGeometry, TorusGeometry, Vector2 } from 'three'
import { between, dist, merge, type Part, type V3 } from './geo'
import type { Outfit } from '../lib/content'

/**
 * Procedural "miniature figurine" people, built to the opt-v1 review spec.
 * At gameplay distance a person is ~44 px tall, so only silhouette and value read:
 *   height 1.75 (no hat), head 0.28 tall → 1 : 6.25 · visible neck gap · sloped shoulders 0.48
 *   vs hips 0.36 · body flattened to 0.7 depth (an ellipse from above, not a pawn) · arms 6°
 *   off the body ending in skin-coloured hands · small dark feet pointing forward.
 * Smooth shading, ≥ 12 radial segments, no boxes.
 *
 * Builders take real colours (hero figures) or default to white/greyscale so instanceColor
 * can supply the hue (instanced crowd: vertex colour × instance colour).
 */

export type Garment = 'gown' | 'coat' | 'tunic' | 'jacket'
export type HatKind = 'bowler' | 'straw' | 'turban' | 'peaked' | 'fedora' | 'cap' | 'hair'
export type LegStyle = 'full' | 'rolled' | 'puttee'
export type ArmPose = 'down' | 'pull' | 'raised'

export const HIP_Y = 0.82
export const LEG_X = 0.085
export const SHOULDER: V3 = [0.235, 1.33, 0]
const DEPTH = 0.7
const W = '#ffffff'

const lerpCol = (hex: string, k: number) => {
  // greyscale multiplier for detail on tintable parts; real colours are darkened instead
  if (hex === W) { const g = Math.round(255 * k).toString(16).padStart(2, '0'); return `#${g}${g}${g}` }
  const n = parseInt(hex.slice(1), 16)
  const c = (sh: number) => Math.round(((n >> sh) & 255) * k).toString(16).padStart(2, '0')
  return `#${c(16)}${c(8)}${c(0)}`
}

// hem → hips → waist → chest → sloped shoulder → neck base
const TOP: [number, number][] = [[0.165, 1.06], [0.2, 1.25], [0.24, 1.335], [0.205, 1.395], [0.1, 1.422], [0.05, 1.43]]
const PROFILES: Record<Garment, [number, number][]> = {
  gown: [[0.19, 0.07], [0.2, 0.4], [0.188, 0.8], [0.18, 0.95], ...TOP],
  coat: [[0.235, 0.5], [0.205, 0.75], [0.18, 0.95], ...TOP],
  tunic: [[0.19, 0.78], [0.18, 0.95], ...TOP],
  jacket: [[0.205, 0.84], [0.198, 1.0], [0.2, 1.2], [0.24, 1.335], [0.205, 1.395], [0.1, 1.422], [0.05, 1.43]],
}

export function garmentFor(o: Outfit): Garment {
  if (o.hat === 'turban' || o.hat === 'peaked') return 'tunic'
  if (o.hat === 'bowler') return 'coat'
  if (o.hat === 'fedora') return 'gown'
  return 'jacket'
}
export const hatFor = (o: Outfit): HatKind => (o.hat === 'none' || !o.hat ? 'hair' : (o.hat as HatKind))
export const legStyleFor = (o: Outfit): LegStyle => (o.hat === 'straw' ? 'rolled' : o.hat === 'turban' ? 'puttee' : 'full')
export const hasLegs = (g: Garment) => g !== 'gown'

/** Torso only (no arms): lathe body, flattened, with greyscale/colour detail. */
export function torsoParts(kind: Garment, color = W): Part[] {
  const prof = PROFILES[kind]
  const pts = [new Vector2(0, prof[0][1]), ...prof.map(([r, y]) => new Vector2(r, y))]
  const parts: Part[] = [{ g: new LatheGeometry(pts, 16), color, s: [1, 1, DEPTH] }]
  if (kind === 'tunic') parts.push({ g: new TorusGeometry(0.168, 0.02, 6, 20), color: lerpCol(color, 0.3), p: [0, 1.0, 0], r: [Math.PI / 2, 0, 0], s: [1, DEPTH, 1] })
  if (kind === 'coat') parts.push({ g: new SphereGeometry(0.06, 8, 6), color: color === W ? '#f0f0f0' : '#e4ddcf', p: [0, 1.36, 0.155], s: [0.9, 1.3, 0.35] })
  if (kind === 'gown') {
    // feet peeking out from the hem (gown wearers have no leg meshes)
    for (const sx of [-1, 1]) parts.push({ g: new SphereGeometry(1, 10, 6), color: lerpCol(color === W ? W : '#3a3a3a', color === W ? 0.18 : 0.6), p: [sx * LEG_X, 0.035, 0.07], s: [0.05, 0.03, 0.1] })
  }
  return parts
}

export function armEnd(pose: ArmPose, sx: number): V3 {
  if (pose === 'pull') return [sx * 0.3, 0.98, 0.25]
  if (pose === 'raised') return [sx * 0.28, 1.86, 0.18]
  return [sx * 0.3, 0.76, 0.03]
}

/** Sleeve + hand for one side, in figure space. */
export function armParts(pose: ArmPose, sx: number, sleeve = W, skin = W, sleeveOnly = false): Part[] {
  const a: V3 = [sx * SHOULDER[0], SHOULDER[1], SHOULDER[2]], b = armEnd(pose, sx)
  const len = dist(a, b)
  const parts: Part[] = [between(new CapsuleGeometry(0.045, len - 0.09, 4, 10), a, b, sleeve)]
  if (!sleeveOnly) parts.push({ g: new SphereGeometry(0.05, 10, 8), color: skin, p: b })
  return parts
}

export function headParts(skin = W, beard?: string): Part[] {
  const parts: Part[] = [
    { g: new CylinderGeometry(0.048, 0.05, 0.08, 10), color: skin, p: [0, 1.45, 0] },
    { g: new SphereGeometry(1, 16, 12), color: skin, p: [0, 1.61, 0.005], s: [0.1, 0.14, 0.105] },
  ]
  if (beard) parts.push({ g: new SphereGeometry(1, 12, 8), color: beard, p: [0, 1.53, 0.045], s: [0.085, 0.07, 0.07] })
  return parts
}

export function hatParts(kind: HatKind, color = W): Part[] {
  switch (kind) {
    case 'bowler': return [
      { g: new SphereGeometry(1, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), color, p: [0, 1.69, 0], s: [0.112, 0.12, 0.118] },
      { g: new CylinderGeometry(0.17, 0.17, 0.018, 20), color, p: [0, 1.695, 0] }]
    case 'straw': return [
      { g: new ConeGeometry(0.36, 0.17, 20, 1, true), color, p: [0, 1.79, 0] },
      { g: new CylinderGeometry(0.36, 0.36, 0.012, 20), color: lerpCol(color, 0.85), p: [0, 1.705, 0] }]
    case 'turban': return [
      { g: new SphereGeometry(1, 16, 10), color, p: [0, 1.7, -0.008], s: [0.125, 0.105, 0.13] },
      { g: new ConeGeometry(0.06, 0.12, 10), color, p: [0, 1.79, 0.055], r: [0.25, 0, 0] }]
    case 'peaked': return [
      { g: new CylinderGeometry(0.125, 0.112, 0.09, 16), color, p: [0, 1.74, 0] },
      { g: new CylinderGeometry(0.1, 0.1, 0.014, 12, 1, false, -Math.PI / 2, Math.PI), color: lerpCol(color, 0.5), p: [0, 1.7, 0.06], s: [1, 1, 0.9] }]
    case 'fedora': return [
      { g: new CylinderGeometry(0.1, 0.115, 0.11, 16), color, p: [0, 1.75, 0] },
      { g: new CylinderGeometry(0.19, 0.19, 0.015, 20), color, p: [0, 1.695, 0] }]
    case 'cap': return [
      { g: new SphereGeometry(1, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), color, p: [0, 1.66, 0], s: [0.112, 0.08, 0.118] },
      { g: new CylinderGeometry(0.07, 0.07, 0.012, 12, 1, false, -Math.PI / 2, Math.PI), color, p: [0, 1.67, 0.08] }]
    case 'hair': return [{ g: new SphereGeometry(1, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), color, p: [0, 1.625, -0.01], s: [0.106, 0.13, 0.112] }]
  }
}

/** One leg hanging from the hip pivot (origin at hip, pointing -Y). */
export function legParts(style: LegStyle, trousers = W, skin = W): Part[] {
  const foot = (c: string): Part => ({ g: new SphereGeometry(1, 10, 6), color: c, p: [0, -0.79, 0.05], s: [0.05, 0.03, 0.1] })
  const shoe = trousers === W ? lerpCol(W, 0.18) : '#1c1814'
  if (style === 'rolled') return [
    { g: new CapsuleGeometry(0.064, 0.42, 4, 10), color: trousers, p: [0, -0.26, 0] },
    { g: new CapsuleGeometry(0.044, 0.22, 4, 8), color: skin, p: [0, -0.6, 0] },
    foot(trousers === W ? lerpCol(W, 0.35) : '#4a3a26')]
  if (style === 'puttee') return [
    { g: new CapsuleGeometry(0.064, 0.34, 4, 10), color: trousers, p: [0, -0.22, 0] },
    { g: new CapsuleGeometry(0.057, 0.26, 4, 10), color: trousers === W ? lerpCol(W, 0.8) : '#b8a77e', p: [0, -0.58, 0] },
    foot(shoe)]
  return [{ g: new CapsuleGeometry(0.062, 0.62, 4, 10), color: trousers, p: [0, -0.39, 0] }, foot(shoe)]
}

// ---------- cached geometries (shared by every figure) ----------
const cache = new Map<string, ReturnType<typeof merge>>()
export const cached = (key: string, build: () => Part[]) => {
  let g = cache.get(key)
  if (!g) { g = merge(build()); cache.set(key, g) }
  return g
}

/** Hero figure: everything above the hips in one coloured geometry. */
export const upperGeo = (o: Outfit, pose: ArmPose = 'down') => cached(`up:${pose}:${JSON.stringify(o)}`, () => {
  const g = garmentFor(o)
  return [
    ...torsoParts(g, o.coat),
    ...armParts(pose, -1, o.coat, o.skin), ...armParts(pose, 1, o.coat, o.skin),
    ...headParts(o.skin, o.hat === 'turban' ? '#1f1a17' : undefined),
    ...hatParts(hatFor(o), o.hatColor),
  ]
})
export const legGeo = (o: Outfit) => cached(`leg:${legStyleFor(o)}:${o.trousers}:${o.skin}`, () => legParts(legStyleFor(o), o.trousers, o.skin))
