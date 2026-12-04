import { useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { BoxGeometry, CylinderGeometry, InstancedMesh, MeshStandardMaterial, Object3D, PlaneGeometry, SphereGeometry, type CanvasTexture, type Group } from 'three'
import { merge, type Part } from './geo'
import { BAND, facade, sign, signAspect, type FacadeSpec } from './textures'

type Sign = { text: string; x: number; y: number; h: number; sub?: string; bg?: string; fg?: string }
type B = { x0: number; x1: number; side: 'n' | 's'; h: number; depth?: number; f: Omit<FacadeSpec, 'floors' | 'seed'>; floors: number; signs?: Sign[]; awning?: string; tower?: boolean; label?: string }

const SIDEWALK = 8.6
const CUT = 2.2
// Nanking Road, compressed: west (Louza) on the left, the Bund off to the east (right).
const BUILDINGS: B[] = [
  { x0: -46, x1: -34, side: 'n', h: 8, floors: 3, f: { wall: '#9c6b4e', bays: 4, style: 'shop' }, awning: '#6b2f24', signs: [{ text: 'SILKS & SATINS', x: 0, y: 4.3, h: 0.75 }] },
  { x0: -34, x1: -19, side: 'n', h: 10, floors: 3, depth: 9, f: { wall: '#a49b8c', bays: 5, style: 'police' }, signs: [{ text: 'LOUZA POLICE STATION', x: 0, y: 4.3, h: 1.0, sub: 'SHANGHAI MUNICIPAL POLICE', bg: '#20262e', fg: '#e8e2d0' }], label: 'louza' },
  { x0: -19, x1: -12, side: 'n', h: 7, floors: 3, f: { wall: '#b58a62', bays: 3, style: 'shop' }, awning: '#2f4a3a', signs: [{ text: 'CLOCKS & WATCHES', x: 0, y: 4.3, h: 0.7 }] },
  { x0: -12, x1: 0, side: 'n', h: 15, floors: 5, f: { wall: '#d6c7a6', bays: 5, style: 'store' }, tower: true, signs: [{ text: 'THE SINCERE CO.', x: 0, y: 7.4, h: 1.1, sub: 'DEPARTMENT STORE · EST. 1917', bg: '#5a1d14', fg: '#f1d48a' }], label: 'sincere' },
  { x0: 0, x1: 10, side: 'n', h: 8, floors: 3, f: { wall: '#8e5f45', bays: 4, style: 'shop' }, awning: '#7a1f17', signs: [{ text: 'PHARMACY', x: -2.4, y: 4.3, h: 0.7, bg: '#183a2e' }, { text: 'BOOKS', x: 2.6, y: 4.3, h: 0.7 }] },
  { x0: 10, x1: 20, side: 'n', h: 9, floors: 3, f: { wall: '#b9a27f', bays: 4, style: 'stone' } },
  { x0: 20, x1: 31, side: 'n', h: 7.5, floors: 3, f: { wall: '#a0704f', bays: 4, style: 'shop' }, awning: '#4a3b2a', signs: [{ text: 'FOREIGN GOODS', x: 0, y: 4.2, h: 0.75, bg: '#7a1f17' }] },
  { x0: 31, x1: 46, side: 'n', h: 11, floors: 4, f: { wall: '#c2b597', bays: 5, style: 'stone' } },

  { x0: -46, x1: -31, side: 's', h: 9, floors: 3, f: { wall: '#b89c78', bays: 5, style: 'stone' } },
  { x0: -31, x1: -20, side: 's', h: 7, floors: 3, f: { wall: '#94634a', bays: 4, style: 'shop' }, awning: '#2f4a3a' },
  { x0: -20, x1: -13, side: 's', h: 8, floors: 3, f: { wall: '#a8825f', bays: 3, style: 'shop' }, awning: '#6b2f24' },
  { x0: -13, x1: 0, side: 's', h: 15, floors: 5, f: { wall: '#cfc0a0', bays: 5, style: 'store' }, signs: [{ text: 'THE WING ON CO.', x: 0, y: 7.4, h: 1.1, sub: 'DEPARTMENT STORE · EST. 1918', bg: '#18324a', fg: '#f1d48a' }], label: 'wingon' },
  { x0: 0, x1: 14, side: 's', h: 8, floors: 3, f: { wall: '#9a6a4c', bays: 5, style: 'shop' }, awning: '#4a3b2a' },
  { x0: 14, x1: 30, side: 's', h: 12, floors: 4, depth: 10, f: { wall: '#c9bfa8', bays: 6, style: 'hong' }, signs: [{ text: 'LYLE, GRESHAM & CO.', x: 0, y: 6.5, h: 1.0, sub: 'TRADING HOUSE (FICTIONAL)', bg: '#1d2a22', fg: '#e8dcc0' }], label: 'hong' },
  { x0: 30, x1: 46, side: 's', h: 9, floors: 3, f: { wall: '#ad8a66', bays: 5, style: 'shop' }, awning: '#6b2f24' },
]

/**
 * A box whose `face` (BoxGeometry order: +x −x +y −y +z −z) shows the texture and whose
 * other faces sample the plain wall band at the top of the same texture: 1 material, 1 draw call.
 */
function bandedBox(w: number, h: number, d: number, face: number, map: CanvasTexture) {
  const g = new BoxGeometry(w, h, d)
  const uv = g.attributes.uv
  const H = (map.image as HTMLCanvasElement).height
  const top = 1 - BAND / H, band = 1 - BAND / 2 / H
  for (let f = 0; f < 6; f++) for (let k = 0; k < 4; k++) {
    const i = f * 4 + k
    if (f === face) uv.setY(i, uv.getY(i) * top)
    else uv.setXY(i, 0.5, band)
  }
  g.clearGroups()
  return g
}

/** The street for #/walk: both sides as full façades, with the Louza block (`exclude`) left to the Blender section. */
export default function World({ exclude }: { exclude: [number, number] }) {
  // `exclude`: an x-range where a Blender-built section replaces these placeholder buildings, lamps and ground
  const outside = (x0: number, x1: number) => x1 <= exclude[0] || x0 >= exclude[1]
  const buildings = BUILDINGS.map((b, i) => [b, i] as const).filter(([b]) => outside(b.x0, b.x1))
  return (
    <group>
      <StreetGround exclude={exclude} />
      <group userData={{ part: 'buildings' }}>
        {buildings.map(([b, i]) => <Building key={i} b={b} seed={i} />)}
        <Decor exclude={exclude} />
      </group>
      <Lamps exclude={exclude} />
      <BundEnd />
    </group>
  )
}

const groundMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.95 })

/** Ground for the first-person street: pavements at 0.12 m, and nothing inside the Blender section's range. The tram tracks are src/walk/TramTracks.tsx. */
function StreetGround({ exclude }: { exclude: [number, number] }) {
  const geo = useMemo(() => {
    const segs: [number, number][] = [[-70, exclude[0]], [exclude[1], 70]]
    const parts: Part[] = [{ g: new PlaneGeometry(140, 70), color: '#8d8270', p: [0, -0.03, 0], r: [-Math.PI / 2, 0, 0] }]
    for (const [a, b] of segs) {
      const L = b - a, c = (a + b) / 2
      for (const s of [-1, 1]) {
        parts.push({ g: new BoxGeometry(L, 0.15, 3.6), color: '#b3a994', p: [c, 0.045, s * 6.8] })
        parts.push({ g: new BoxGeometry(L, 0.16, 0.18), color: '#9e9a90', p: [c, 0.05, s * 5] })
      }
    }
    return merge(parts)
  }, [exclude])
  return <mesh geometry={geo} material={groundMat} receiveShadow userData={{ part: 'ground' }} />
}

function Building({ b, seed }: { b: B; seed: number }) {
  const depth = b.depth ?? 8
  const w = b.x1 - b.x0
  const n = b.side === 'n' ? -1 : 1           // north side sits at -z, south at +z
  const faceZ = n * SIDEWALK
  const { geo, mat } = useMemo(() => {
    const map = facade({ ...b.f, floors: b.floors, seed })
    return { geo: bandedBox(w - 0.15, b.h, depth, b.side === 'n' ? 4 : 5, map), mat: new MeshStandardMaterial({ map, roughness: 0.9 }) }
  }, [b, seed, w, depth, n])
  return (
    <group>
      <mesh geometry={geo} material={mat} position={[(b.x0 + b.x1) / 2, b.h / 2, n * (SIDEWALK + depth / 2)]} castShadow receiveShadow />
      {b.signs?.map((s, i) => {
        const map = sign(s.text, { sub: s.sub, bg: s.bg, fg: s.fg })
        return (
          s.h > 0 && <mesh key={i} position={[(b.x0 + b.x1) / 2 - n * s.x, s.y, faceZ - n * 0.35]} rotation-y={b.side === 'n' ? 0 : Math.PI} userData={{ part: 'signs' }}>
            <planeGeometry args={[s.h * signAspect(map), s.h]} />
            <meshStandardMaterial map={map} roughness={0.8} />
          </mesh>
        )
      })}
    </group>
  )
}

/** Cornices, awnings and the Sincere tower: one vertex-coloured mesh for the whole street. */
const decorParts = (b: B): Part[] => {
  const w = b.x1 - b.x0, cx = (b.x0 + b.x1) / 2
  const parts: Part[] = []
  if (b.side === 'n') parts.push({ g: new BoxGeometry(w - 0.1, 0.35, 0.9), color: '#5e5244', p: [cx, b.h + 0.15, -SIDEWALK - 0.3] })
  if (b.awning) parts.push(b.side === 'n'
    ? { g: new BoxGeometry(w - 0.6, 0.06, 1.4), color: b.awning, p: [cx, 2.9, -SIDEWALK + 0.6], r: [0.35, 0, 0] }
    : { g: new BoxGeometry(w - 0.6, 0.08, 1), color: b.awning, p: [cx, CUT + 0.04, SIDEWALK + 0.5] })
  if (b.tower && b.side === 'n') {
    const x = b.x0 + 2, z = -SIDEWALK - 2, y = b.h
    parts.push(
      { g: new BoxGeometry(3, 4, 3), color: '#d9ccae', p: [x, y + 2, z] },
      { g: new CylinderGeometry(1.1, 1.3, 1.8, 12), color: '#d9ccae', p: [x, y + 4.9, z] },
      { g: new SphereGeometry(1.1, 12, 6, 0, Math.PI * 2, 0, Math.PI / 2), color: '#6f7d6a', p: [x, y + 5.8, z] },
      { g: new CylinderGeometry(0.05, 0.05, 1.8, 6), color: '#333333', p: [x, y + 7.6, z] },
    )
  }
  return parts
}
const DECOR = merge(BUILDINGS.flatMap(decorParts))
const decorMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.85 })
function Decor({ exclude }: { exclude?: [number, number] }) {
  const geo = useMemo(() => exclude ? merge(BUILDINGS.filter((b) => b.x1 <= exclude[0] || b.x0 >= exclude[1]).flatMap(decorParts)) : DECOR, [exclude])
  return <mesh geometry={geo} material={decorMat} castShadow receiveShadow />
}

// North lamps inside the crowd zone at Louza are left out; the south row (nearest the camera) is halved.
const LAMP_XS = Array.from({ length: 10 }, (_, i) => -42 + i * 9.3)
const LAMPS: [number, number][] = [
  ...LAMP_XS.filter((x) => x < -36 || x > -15).map((x): [number, number] => [x, -5.4]),
  ...LAMP_XS.filter((_, i) => i % 2 === 1).map((x): [number, number] => [x, 5.4]),
]

/** Street lamps as two instanced draws, mid bronze-green so they stop dominating the foreground. */
function Lamps({ exclude }: { exclude?: [number, number] }) {
  const posts = useRef<InstancedMesh>(null), globes = useRef<InstancedMesh>(null)
  const lamps = useMemo(() => LAMPS.filter(([x]) => !exclude || x < exclude[0] || x > exclude[1]), [exclude])
  useLayoutEffect(() => {
    const o = new Object3D()
    lamps.forEach(([x, z], i) => {
      o.position.set(x, 1.6, z); o.updateMatrix(); posts.current!.setMatrixAt(i, o.matrix)
      o.position.set(x, 3.3, z); o.updateMatrix(); globes.current!.setMatrixAt(i, o.matrix)
    })
    posts.current!.instanceMatrix.needsUpdate = true
    globes.current!.instanceMatrix.needsUpdate = true
  }, [lamps])
  return (
    <group userData={{ part: 'lamps' }}>
      <instancedMesh ref={posts} args={[undefined, undefined, lamps.length]}>
        <cylinderGeometry args={[0.035, 0.055, 3.2, 10]} />
        <meshStandardMaterial color="#6a6650" roughness={0.6} />
      </instancedMesh>
      <instancedMesh ref={globes} args={[undefined, undefined, lamps.length]}>
        <sphereGeometry args={[0.15, 12, 8]} />
        <meshStandardMaterial color="#f4e2b0" emissive="#b8923e" emissiveIntensity={0.35} />
      </instancedMesh>
    </group>
  )
}

function BundEnd() {
  const flag = useRef<Group>(null)
  useFrame(({ clock }) => { if (flag.current) flag.current.rotation.y = Math.sin(clock.elapsedTime * 1.3) * 0.15 })
  return (
    <group userData={{ part: 'bund' }}>
      <mesh rotation-x={-Math.PI / 2} position={[63, 0.01, 0]}><planeGeometry args={[18, 70]} /><meshStandardMaterial color="#7f8a80" /></mesh>
      <group position={[45, 0, 0]}>
        <mesh castShadow position={[0, 1.5, 0]}><cylinderGeometry args={[0.07, 0.07, 3, 8]} /><meshStandardMaterial color="#2a2622" /></mesh>
        <group ref={flag} position={[0, 2.6, 0]}>
          <mesh position={[0.9, 0, 0]}><planeGeometry args={[1.8, 0.7]} /><meshStandardMaterial map={sign('THE BUND →', { sub: 'ARCHIVE ONLY', bg: '#efe4c8', fg: '#231b13' })} side={2} /></mesh>
        </group>
      </group>
    </group>
  )
}
