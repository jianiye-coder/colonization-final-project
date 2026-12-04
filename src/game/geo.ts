import { BufferAttribute, BufferGeometry, Color, Euler, Matrix4, Quaternion, Vector3 } from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'

export type V3 = [number, number, number]
export type Part = { g: BufferGeometry; color: string; p?: V3; r?: V3; s?: V3; q?: Quaternion }

const m4 = new Matrix4(), q = new Quaternion(), e = new Euler(), v = new Vector3(), sc = new Vector3()

/**
 * Bake several coloured primitives into ONE geometry with per-vertex colour,
 * so a whole prop (tram, lamp, figure) costs a single draw call.
 */
export function merge(parts: Part[]): BufferGeometry {
  const geos = parts.map(({ g, color, p = [0, 0, 0], r = [0, 0, 0], s = [1, 1, 1], q: rot }) => {
    const geo = g.index ? g.toNonIndexed() : g.clone()
    geo.applyMatrix4(m4.compose(v.set(...p), rot ?? q.setFromEuler(e.set(...r)), sc.set(...s)))
    const c = new Color(color)
    const n = geo.attributes.position.count
    const col = new Float32Array(n * 3)
    for (let i = 0; i < n; i++) { col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b }
    geo.setAttribute('color', new BufferAttribute(col, 3))
    geo.deleteAttribute('uv')
    return geo
  })
  const out = mergeGeometries(geos)
  if (!out) throw new Error('merge: incompatible geometries')
  out.computeBoundingSphere()
  return out
}
