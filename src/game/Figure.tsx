import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import type { Group } from 'three'
import type { Outfit } from '../lib/content'

type Props = {
  outfit: Outfit
  /** returns current speed (0 = idle) so the walk cycle can run without re-rendering */
  speed?: () => number
  rickshaw?: boolean
  scale?: number
}

export default function Figure({ outfit, speed, rickshaw, scale = 1 }: Props) {
  const legL = useRef<Group>(null), legR = useRef<Group>(null), body = useRef<Group>(null)
  const phase = useRef(Math.random() * 6)

  useFrame((_, dt) => {
    const v = speed?.() ?? 0
    phase.current += dt * (v > 0.05 ? 9 : 1.5)
    const swing = v > 0.05 ? Math.sin(phase.current) * 0.6 : 0
    if (legL.current) legL.current.rotation.x = swing
    if (legR.current) legR.current.rotation.x = -swing
    if (body.current) body.current.position.y = v > 0.05 ? Math.abs(Math.sin(phase.current)) * 0.06 : Math.sin(phase.current) * 0.012
  })

  return (
    <group scale={scale}>
      <group ref={body}>
        {/* legs pivot at the hip */}
        <group ref={legL} position={[-0.13, 0.82, 0]}><mesh castShadow position={[0, -0.41, 0]}><boxGeometry args={[0.17, 0.82, 0.2]} /><meshStandardMaterial color={outfit.trousers} flatShading /></mesh></group>
        <group ref={legR} position={[0.13, 0.82, 0]}><mesh castShadow position={[0, -0.41, 0]}><boxGeometry args={[0.17, 0.82, 0.2]} /><meshStandardMaterial color={outfit.trousers} flatShading /></mesh></group>
        <mesh castShadow position={[0, 1.18, 0]}><boxGeometry args={[0.5, 0.74, 0.3]} /><meshStandardMaterial color={outfit.coat} flatShading /></mesh>
        <mesh castShadow position={[-0.31, 1.15, 0]}><boxGeometry args={[0.12, 0.62, 0.14]} /><meshStandardMaterial color={outfit.coat} flatShading /></mesh>
        <mesh castShadow position={[0.31, 1.15, 0]}><boxGeometry args={[0.12, 0.62, 0.14]} /><meshStandardMaterial color={outfit.coat} flatShading /></mesh>
        <mesh castShadow position={[0, 1.72, 0]}><icosahedronGeometry args={[0.2, 1]} /><meshStandardMaterial color={outfit.skin} flatShading /></mesh>
        <Hat kind={outfit.hat} color={outfit.hatColor} />
      </group>
      {rickshaw && <Rickshaw />}
    </group>
  )
}

function Hat({ kind, color }: { kind: string; color: string }) {
  const m = <meshStandardMaterial color={color} flatShading />
  switch (kind) {
    case 'bowler':
      return <group position={[0, 1.86, 0]}>
        <mesh castShadow position={[0, 0.06, 0]}><sphereGeometry args={[0.17, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2]} />{m}</mesh>
        <mesh castShadow><cylinderGeometry args={[0.28, 0.28, 0.03, 12]} />{m}</mesh>
      </group>
    case 'straw':
      return <mesh castShadow position={[0, 1.95, 0]}><coneGeometry args={[0.42, 0.22, 10]} />{m}</mesh>
    case 'turban':
      return <mesh castShadow position={[0, 1.88, 0]} scale={[1, 0.8, 1]}><icosahedronGeometry args={[0.23, 1]} />{m}</mesh>
    case 'peaked':
      return <group position={[0, 1.88, 0]}>
        <mesh castShadow><cylinderGeometry args={[0.2, 0.19, 0.12, 10]} />{m}</mesh>
        <mesh castShadow position={[0, -0.04, 0.17]}><boxGeometry args={[0.26, 0.02, 0.14]} /><meshStandardMaterial color="#111" /></mesh>
      </group>
    case 'fedora':
      return <group position={[0, 1.88, 0]}>
        <mesh castShadow position={[0, 0.06, 0]}><cylinderGeometry args={[0.15, 0.17, 0.14, 10]} />{m}</mesh>
        <mesh castShadow><cylinderGeometry args={[0.27, 0.27, 0.025, 12]} />{m}</mesh>
      </group>
    case 'cap':
      return <mesh castShadow position={[0, 1.86, 0]}><sphereGeometry args={[0.2, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2]} />{m}</mesh>
    default:
      return null
  }
}

function Rickshaw() {
  const wood = <meshStandardMaterial color="#3b2a1c" flatShading />
  return (
    <group position={[0, 0, -1.7]}>
      {/* shafts to the puller's hands */}
      <mesh castShadow position={[-0.38, 0.95, 0.75]} rotation={[0.18, 0, 0]}><boxGeometry args={[0.05, 0.05, 1.9]} />{wood}</mesh>
      <mesh castShadow position={[0.38, 0.95, 0.75]} rotation={[0.18, 0, 0]}><boxGeometry args={[0.05, 0.05, 1.9]} />{wood}</mesh>
      <mesh castShadow position={[0, 0.95, -0.25]}><boxGeometry args={[0.8, 0.12, 0.7]} />{wood}</mesh>
      <mesh castShadow position={[0, 1.3, -0.55]} rotation={[-0.2, 0, 0]}><boxGeometry args={[0.8, 0.7, 0.08]} /><meshStandardMaterial color="#1f1b18" flatShading /></mesh>
      <mesh castShadow position={[0, 1.75, -0.4]} rotation={[0.5, 0, 0]}><boxGeometry args={[0.86, 0.04, 0.7]} /><meshStandardMaterial color="#2c2a26" flatShading /></mesh>
      {[-0.5, 0.5].map((x) => (
        <mesh key={x} castShadow position={[x, 0.6, -0.3]} rotation={[0, Math.PI / 2, 0]}><torusGeometry args={[0.58, 0.04, 6, 18]} /><meshStandardMaterial color="#1a1614" /></mesh>
      ))}
    </group>
  )
}
