import { useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Color, Object3D, type Group, type InstancedMesh } from 'three'
import Figure from './Figure'
import type { Outfit } from '../lib/content'
import { useGame } from '../lib/store'

const rand = (a: number, b: number) => a + Math.random() * (b - a)
const pick = <T,>(xs: T[]) => xs[Math.floor(Math.random() * xs.length)]

const COATS = ['#4a4038', '#36404c', '#5b4a3a', '#3d5a7a', '#6a5a48', '#2f3a33', '#5a3f3a', '#7d725e']
const HATS = ['cap', 'none', 'fedora', 'straw', 'none', 'bowler']
const randomOutfit = (): Outfit => ({ coat: pick(COATS), trousers: pick(['#2c2620', '#3b3128', '#262a30']), skin: pick(['#c99a6e', '#d4a77e', '#b98a5f', '#e6c3a0']), hat: pick(HATS), hatColor: pick(['#2a2420', '#1d1a18', '#c9a85c', '#3a3630']) })

/** People who are just going about their day: they walk the pavements and pull rickshaws along the road. */
export function Traffic() {
  const walkers = useMemo(() => Array.from({ length: 12 }, (_, i) => ({
    outfit: randomOutfit(), z: pick([-6.2, -7.4, 6.2, 7.4]) + rand(-0.3, 0.3),
    x: rand(-44, 44), v: rand(1.1, 1.8) * (i % 2 ? 1 : -1), rickshaw: false,
  })).concat(Array.from({ length: 4 }, (_, i) => ({
    outfit: { coat: '#3d5a7a', trousers: '#2f4560', skin: '#c49067', hat: 'straw', hatColor: '#c9a85c' },
    z: i % 2 ? 3.6 : -3.6, x: rand(-40, 40), v: (i % 2 ? -1 : 1) * rand(2.6, 3.4), rickshaw: true,
  }))), [])
  return <>{walkers.map((w, i) => <Walker key={i} {...w} />)}<Tram /></>
}

function Walker({ outfit, z, x, v, rickshaw }: { outfit: Outfit; z: number; x: number; v: number; rickshaw: boolean }) {
  const g = useRef<Group>(null)
  const pos = useRef(x)
  useFrame((_, dt) => {
    pos.current += v * Math.min(dt, 0.05)
    if (pos.current > 50) pos.current = -50
    if (pos.current < -50) pos.current = 50
    if (g.current) g.current.position.x = pos.current
  })
  return (
    <group ref={g} position={[x, 0, z]} rotation-y={v > 0 ? Math.PI / 2 : -Math.PI / 2}>
      <Figure outfit={outfit} speed={() => Math.abs(v)} rickshaw={rickshaw} scale={0.97} />
    </group>
  )
}

function Tram() {
  const g = useRef<Group>(null)
  const x = useRef(-30)
  useFrame((_, dt) => {
    x.current += 3.2 * Math.min(dt, 0.05)
    if (x.current > 60) x.current = -60
    if (g.current) g.current.position.x = x.current
  })
  const cream = <meshStandardMaterial color="#e3d6b4" flatShading />
  return (
    <group ref={g} position={[-30, 0, 1.7]}>
      <mesh castShadow position={[0, 0.9, 0]}><boxGeometry args={[8, 1.1, 2.1]} /><meshStandardMaterial color="#2f5a45" flatShading /></mesh>
      <mesh castShadow position={[0, 2.0, 0]}><boxGeometry args={[8, 1.1, 2.1]} />{cream}</mesh>
      {Array.from({ length: 6 }, (_, i) => (
        <group key={i}>
          <mesh position={[-3.2 + i * 1.28, 2.05, 1.06]}><planeGeometry args={[0.9, 0.65]} /><meshStandardMaterial color="#2b2a28" /></mesh>
          <mesh position={[-3.2 + i * 1.28, 2.05, -1.06]} rotation-y={Math.PI}><planeGeometry args={[0.9, 0.65]} /><meshStandardMaterial color="#2b2a28" /></mesh>
        </group>
      ))}
      <mesh castShadow position={[0, 2.68, 0]}><boxGeometry args={[8.3, 0.18, 2.3]} /><meshStandardMaterial color="#3b3530" /></mesh>
      <mesh position={[0, 3.6, 0]} rotation-z={0.5}><cylinderGeometry args={[0.03, 0.03, 2.2]} /><meshStandardMaterial color="#222" /></mesh>
    </group>
  )
}

/** Afternoon of 30 May: the crowd outside Louza Station and the police line at the gate. */
export function Crowd() {
  const phase = useGame((s) => s.phase)
  const bodies = useRef<InstancedMesh>(null), heads = useRef<InstancedMesh>(null)
  const N = 90
  const people = useMemo(() => Array.from({ length: N }, () => {
    const a = Math.random() * Math.PI, r = Math.sqrt(Math.random())
    return { x: -26 + Math.cos(a) * r * 9, z: -4.6 + Math.sin(a) * r * 7.5, h: rand(0.92, 1.06), c: new Color(pick(COATS)), ph: rand(0, 6) }
  }), [])
  const banners = useMemo(() => Array.from({ length: 7 }, () => ({ x: rand(-33, -19), z: rand(-2.5, 2.5), r: rand(-0.2, 0.2) })), [])
  const dummy = useMemo(() => new Object3D(), [])

  useLayoutEffect(() => {
    people.forEach((p, i) => { bodies.current?.setColorAt(i, p.c); heads.current?.setColorAt(i, new Color(pick(['#c99a6e', '#d4a77e', '#b98a5f']))) })
    if (bodies.current?.instanceColor) bodies.current.instanceColor.needsUpdate = true
    if (heads.current?.instanceColor) heads.current.instanceColor.needsUpdate = true
  }, [people, phase])

  useFrame(({ clock }) => {
    if (!bodies.current || !heads.current) return
    const t = clock.elapsedTime
    people.forEach((p, i) => {
      const bob = Math.abs(Math.sin(t * 2 + p.ph)) * 0.05
      dummy.position.set(p.x + Math.sin(t * 0.7 + p.ph) * 0.08, 0.75 * p.h + bob, p.z); dummy.scale.set(1, p.h, 1); dummy.updateMatrix()
      bodies.current!.setMatrixAt(i, dummy.matrix)
      dummy.position.y = 1.65 * p.h + bob; dummy.scale.setScalar(1); dummy.updateMatrix()
      heads.current!.setMatrixAt(i, dummy.matrix)
    })
    bodies.current.instanceMatrix.needsUpdate = true
    heads.current.instanceMatrix.needsUpdate = true
  })

  if (phase !== 'afternoon') return null
  const constable = (turban: boolean): Outfit => turban
    ? { coat: '#a08a5a', trousers: '#8a7650', skin: '#a8774f', hat: 'turban', hatColor: '#b3261e' }
    : { coat: '#2a3140', trousers: '#232937', skin: '#d4a77e', hat: 'peaked', hatColor: '#1d2230' }
  return (
    <group>
      <instancedMesh ref={bodies} args={[undefined, undefined, N]} castShadow>
        <cylinderGeometry args={[0.24, 0.3, 1.5, 7]} />
        <meshStandardMaterial flatShading />
      </instancedMesh>
      <instancedMesh ref={heads} args={[undefined, undefined, N]} castShadow>
        <icosahedronGeometry args={[0.19, 0]} />
        <meshStandardMaterial flatShading />
      </instancedMesh>
      {banners.map((b, i) => (
        <group key={i} position={[b.x, 0, b.z]} rotation-z={b.r}>
          <mesh position={[0, 1.6, 0]}><cylinderGeometry args={[0.03, 0.03, 3.2]} /><meshStandardMaterial color="#3b2a1c" /></mesh>
          <mesh position={[0.45, 2.8, 0]}><planeGeometry args={[0.9, 0.6]} /><meshStandardMaterial color="#f1ece0" side={2} /></mesh>
        </group>
      ))}
      {/* police line at the station gate */}
      {[-29, -27.8, -26.6, -25.4, -24.2, -23].map((x, i) => (
        <group key={x} position={[x, 0, -7.9]}>
          <Figure outfit={constable(i % 2 === 0)} />
        </group>
      ))}
    </group>
  )
}
