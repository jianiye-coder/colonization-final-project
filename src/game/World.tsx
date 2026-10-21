import { useMemo, useRef } from 'react'
import { useFrame, type ThreeEvent } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import { MeshStandardMaterial, Vector3, type Group } from 'three'
import { facade, section, sign, signAspect, type FacadeSpec } from './textures'
import { BOUNDS, KIOSK, nav } from '../lib/nav'
import { useGame } from '../lib/store'

type Sign = { text: string; x: number; y: number; h: number; sub?: string; bg?: string; fg?: string }
type B = { x0: number; x1: number; side: 'n' | 's'; h: number; depth?: number; f: Omit<FacadeSpec, 'floors' | 'seed'>; floors: number; signs?: Sign[]; awning?: string; tower?: boolean; label?: string }

const SIDEWALK = 8.6
// Nanking Road, compressed: west (Louza) on the left, the Bund off to the east (right).
const BUILDINGS: B[] = [
  { x0: -46, x1: -34, side: 'n', h: 8, floors: 3, f: { wall: '#9c6b4e', bays: 4, style: 'shop' }, awning: '#6b2f24', signs: [{ text: 'SILKS & SATINS', x: 0, y: 4.3, h: 0.75 }] },
  { x0: -34, x1: -19, side: 'n', h: 10, floors: 3, depth: 9, f: { wall: '#a49b8c', bays: 5, style: 'police' }, signs: [{ text: 'LOUZA POLICE STATION', x: 0, y: 7.9, h: 1.2, sub: 'SHANGHAI MUNICIPAL POLICE', bg: '#20262e', fg: '#e8e2d0' }], label: 'louza' },
  { x0: -19, x1: -12, side: 'n', h: 7, floors: 3, f: { wall: '#b58a62', bays: 3, style: 'shop' }, awning: '#2f4a3a', signs: [{ text: 'CLOCKS & WATCHES', x: 0, y: 4.3, h: 0.7 }] },
  { x0: -12, x1: 0, side: 'n', h: 15, floors: 5, f: { wall: '#d6c7a6', bays: 5, style: 'store' }, tower: true, signs: [{ text: 'THE SINCERE CO.', x: 0, y: 12.6, h: 1.3, sub: 'DEPARTMENT STORE · EST. 1917', bg: '#5a1d14', fg: '#f1d48a' }], label: 'sincere' },
  { x0: 0, x1: 10, side: 'n', h: 8, floors: 3, f: { wall: '#8e5f45', bays: 4, style: 'shop' }, awning: '#7a1f17', signs: [{ text: 'PHARMACY', x: -2.4, y: 4.3, h: 0.7, bg: '#183a2e' }, { text: 'BOOKS', x: 2.6, y: 4.3, h: 0.7 }] },
  { x0: 10, x1: 20, side: 'n', h: 9, floors: 3, f: { wall: '#b9a27f', bays: 4, style: 'stone' } },
  { x0: 20, x1: 31, side: 'n', h: 7.5, floors: 3, f: { wall: '#a0704f', bays: 4, style: 'shop' }, awning: '#4a3b2a', signs: [{ text: 'FOREIGN GOODS', x: 0, y: 4.2, h: 0.75, bg: '#7a1f17' }] },
  { x0: 31, x1: 46, side: 'n', h: 11, floors: 4, f: { wall: '#c2b597', bays: 5, style: 'stone' } },

  { x0: -46, x1: -31, side: 's', h: 9, floors: 3, f: { wall: '#b89c78', bays: 5, style: 'stone' } },
  { x0: -31, x1: -20, side: 's', h: 7, floors: 3, f: { wall: '#94634a', bays: 4, style: 'shop' }, awning: '#2f4a3a' },
  { x0: -20, x1: -13, side: 's', h: 8, floors: 3, f: { wall: '#a8825f', bays: 3, style: 'shop' }, awning: '#6b2f24' },
  { x0: -13, x1: 0, side: 's', h: 15, floors: 5, f: { wall: '#cfc0a0', bays: 5, style: 'store' }, tower: true, signs: [{ text: 'THE WING ON CO.', x: 0, y: 12.6, h: 1.3, sub: 'DEPARTMENT STORE · EST. 1918' }], label: 'wingon' },
  { x0: 0, x1: 14, side: 's', h: 8, floors: 3, f: { wall: '#9a6a4c', bays: 5, style: 'shop' }, awning: '#4a3b2a' },
  { x0: 14, x1: 30, side: 's', h: 12, floors: 4, depth: 10, f: { wall: '#c9bfa8', bays: 6, style: 'hong' }, signs: [{ text: 'LYLE, GRESHAM & CO.', x: 0, y: 10.2, h: 1.1, sub: 'TRADING HOUSE (FICTIONAL)' }], label: 'hong' },
  { x0: 30, x1: 46, side: 's', h: 9, floors: 3, f: { wall: '#ad8a66', bays: 5, style: 'shop' }, awning: '#6b2f24' },
]

export default function World() {
  return (
    <group>
      <Ground />
      {BUILDINGS.map((b, i) => b.side === 's' ? <CutBuilding key={i} b={b} /> : <Building key={i} b={b} seed={i} />)}
      <Lamps />
      <Kiosk />
      <BundEnd />
    </group>
  )
}

function Ground() {
  const onDown = (e: ThreeEvent<PointerEvent>) => {
    if (useGame.getState().panel) return
    e.stopPropagation()
    nav.target = new Vector3(
      Math.max(-BOUNDS.x, Math.min(BOUNDS.x, e.point.x)), 0,
      Math.max(-BOUNDS.z, Math.min(BOUNDS.z, e.point.z)))
  }
  return (
    <group>
      <mesh rotation-x={-Math.PI / 2} receiveShadow onPointerDown={onDown}>
        <planeGeometry args={[140, 70]} />
        <meshStandardMaterial color="#8d8270" />
      </mesh>
      {/* sidewalks + kerbs */}
      {[-1, 1].map((s) => (
        <group key={s}>
          <mesh rotation-x={-Math.PI / 2} position={[0, 0.06, s * 6.8]} receiveShadow>
            <planeGeometry args={[100, 3.6]} />
            <meshStandardMaterial color="#b9ab8d" />
          </mesh>
          <mesh position={[0, 0.06, s * 5]} receiveShadow><boxGeometry args={[100, 0.14, 0.18]} /><meshStandardMaterial color="#7b7262" /></mesh>
        </group>
      ))}
      {/* tram tracks: one line each way */}
      {[-1.7, 1.7].flatMap((z) => [z - 0.5, z + 0.5]).map((z) => (
        <mesh key={z} position={[0, 0.02, z]}><boxGeometry args={[110, 0.03, 0.06]} /><meshStandardMaterial color="#6b645a" metalness={0.5} roughness={0.5} /></mesh>
      ))}
    </group>
  )
}

const CUT = 2.2

function Building({ b, seed }: { b: B; seed: number }) {
  const depth = b.depth ?? 8
  const w = b.x1 - b.x0
  const zc = (b.side === 'n' ? -1 : 1) * (SIDEWALK + depth / 2)
  const faceZ = (b.side === 'n' ? -1 : 1) * SIDEWALK
  const front = b.side === 'n' ? 4 : 5
  const mats = useMemo(() => {
    const plain = new MeshStandardMaterial({ color: b.f.wall, flatShading: true })
    const face = new MeshStandardMaterial({ map: facade({ ...b.f, floors: b.floors, seed }) })
    return Array.from({ length: 6 }, (_, i) => (i === front ? face : plain))
  }, [b, seed, front])
  const rotY = b.side === 'n' ? 0 : Math.PI

  return (
    <group>
      <mesh position={[(b.x0 + b.x1) / 2, b.h / 2, zc]} material={mats} castShadow receiveShadow>
        <boxGeometry args={[w - 0.15, b.h, depth]} />
      </mesh>
      {/* cornice */}
      <mesh position={[(b.x0 + b.x1) / 2, b.h + 0.15, faceZ + (b.side === 'n' ? -0.3 : 0.3)]} castShadow>
        <boxGeometry args={[w - 0.1, 0.35, 0.9]} />
        <meshStandardMaterial color="#5e5244" flatShading />
      </mesh>
      {b.tower && <Tower x={b.x0 + 2} z={faceZ + (b.side === 'n' ? -2 : 2)} base={b.h} />}
      {b.awning && (
        <mesh position={[(b.x0 + b.x1) / 2, 2.9, faceZ + (b.side === 'n' ? 0.6 : -0.6)]} rotation-x={b.side === 'n' ? 0.35 : -0.35} castShadow>
          <boxGeometry args={[w - 0.6, 0.06, 1.4]} />
          <meshStandardMaterial color={b.awning} flatShading />
        </mesh>
      )}
      {b.signs?.map((s, i) => {
        const map = sign(s.text, { sub: s.sub, bg: s.bg, fg: s.fg })
        const aspect = signAspect(map)
        return (
          <mesh key={i} position={[(b.x0 + b.x1) / 2 + (b.side === 'n' ? s.x : -s.x), s.y, faceZ + (b.side === 'n' ? 0.35 : -0.35)]} rotation-y={rotY} castShadow>
            <planeGeometry args={[s.h * aspect, s.h]} />
            <meshStandardMaterial map={map} />
          </mesh>
        )
      })}
    </group>
  )
}

/** South side faces away from the camera, so it is shown as a cut section, like an architectural model. */
function CutBuilding({ b }: { b: B }) {
  const depth = b.depth ?? 8
  const w = b.x1 - b.x0
  const main = b.signs?.[0]
  const mats = useMemo(() => {
    const wall = new MeshStandardMaterial({ color: b.f.wall, flatShading: true })
    const top = new MeshStandardMaterial({ map: section(main?.text ?? '', main?.sub, Math.round(w * 36)) })
    return [wall, wall, top, wall, wall, wall]
  }, [b, main, w])
  return (
    <group>
      <mesh position={[(b.x0 + b.x1) / 2, CUT / 2, SIDEWALK + depth / 2]} material={mats} castShadow receiveShadow>
        <boxGeometry args={[w - 0.15, CUT, depth]} />
      </mesh>
      {b.awning && (
        <mesh position={[(b.x0 + b.x1) / 2, CUT + 0.04, SIDEWALK + 0.5]} castShadow>
          <boxGeometry args={[w - 0.6, 0.08, 1]} />
          <meshStandardMaterial color={b.awning} flatShading />
        </mesh>
      )}
    </group>
  )
}

function Tower({ x, z, base }: { x: number; z: number; base: number }) {
  const stone = <meshStandardMaterial color="#d9ccae" flatShading />
  return (
    <group position={[x, base, z]}>
      <mesh castShadow position={[0, 2, 0]}><boxGeometry args={[3, 4, 3]} />{stone}</mesh>
      <mesh castShadow position={[0, 4.9, 0]}><cylinderGeometry args={[1.1, 1.3, 1.8, 8]} />{stone}</mesh>
      <mesh castShadow position={[0, 6.2, 0]}><sphereGeometry args={[1.1, 8, 6, 0, Math.PI * 2, 0, Math.PI / 2]} /><meshStandardMaterial color="#6f7d6a" flatShading /></mesh>
      <mesh castShadow position={[0, 7.6, 0]}><cylinderGeometry args={[0.05, 0.05, 1.8]} /><meshStandardMaterial color="#333" /></mesh>
    </group>
  )
}

function Lamps() {
  const xs = useMemo(() => Array.from({ length: 10 }, (_, i) => -42 + i * 9.3), [])
  return (
    <group>
      {xs.flatMap((x) => [-5.4, 5.4].map((z) => (
        <group key={`${x}${z}`} position={[x, 0, z]}>
          <mesh castShadow position={[0, 1.9, 0]}><cylinderGeometry args={[0.05, 0.08, 3.8, 6]} /><meshStandardMaterial color="#2a2622" /></mesh>
          <mesh position={[0, 3.9, 0]}><icosahedronGeometry args={[0.2, 0]} /><meshStandardMaterial color="#f4e2b0" emissive="#b8923e" emissiveIntensity={0.4} /></mesh>
        </group>
      )))}
    </group>
  )
}

function Kiosk() {
  const nearest = useGame((s) => s.nearest)
  const open = useGame((s) => s.open)
  return (
    <group position={[KIOSK.x, 0, KIOSK.z]}>
      <mesh castShadow position={[0, 1.1, 0]} onClick={(e) => { e.stopPropagation(); open({ kind: 'archive', tab: 'cards' }) }}>
        <boxGeometry args={[1.8, 2.2, 1.2]} />
        <meshStandardMaterial color="#3d4a3a" flatShading />
      </mesh>
      <mesh castShadow position={[0, 2.35, 0]}><boxGeometry args={[2.2, 0.15, 1.6]} /><meshStandardMaterial color="#2b2420" /></mesh>
      <mesh position={[0, 1.3, -0.61]} rotation-y={Math.PI}><planeGeometry args={[1.6, 0.9]} /><meshStandardMaterial map={sign('ARCHIVE', { sub: 'READ THE RECORD', bg: '#efe4c8', fg: '#231b13' })} /></mesh>
      {[-0.5, 0, 0.5].map((x) => <mesh key={x} position={[x, 0.9, -0.62]} rotation-y={Math.PI}><planeGeometry args={[0.38, 0.5]} /><meshStandardMaterial color="#e9e0c9" /></mesh>)}
      <Html position={[0, 3.1, 0]} center distanceFactor={16} zIndexRange={[5, 0]}>
        <div className={`wlabel${nearest === 'kiosk' ? ' is-near' : ''}`}>
          <b>Archive Station</b><span>cards &amp; places</span>
          {nearest === 'kiosk' && <kbd>E · Open</kbd>}
        </div>
      </Html>
    </group>
  )
}

function BundEnd() {
  const flag = useRef<Group>(null)
  useFrame(({ clock }) => { if (flag.current) flag.current.rotation.y = Math.sin(clock.elapsedTime * 1.3) * 0.15 })
  return (
    <group>
      <mesh rotation-x={-Math.PI / 2} position={[63, 0.01, 0]}><planeGeometry args={[18, 70]} /><meshStandardMaterial color="#7f8a80" /></mesh>
      <group position={[45, 0, 0]}>
        <mesh castShadow position={[0, 1.5, 0]}><cylinderGeometry args={[0.07, 0.07, 3]} /><meshStandardMaterial color="#2a2622" /></mesh>
        <group ref={flag} position={[0, 2.6, 0]}>
          <mesh position={[0.9, 0, 0]}><planeGeometry args={[1.8, 0.7]} /><meshStandardMaterial map={sign('THE BUND →', { sub: 'ARCHIVE ONLY', bg: '#efe4c8', fg: '#231b13' })} side={2} /></mesh>
        </group>
      </group>
    </group>
  )
}
