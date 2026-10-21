import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { MeshStandardMaterial, type Group } from 'three'
import type { Outfit } from '../lib/content'
import { HIP_Y, LEG_X, garmentFor, hasLegs, legGeo, upperGeo } from './people'
import { rickshawGeo, rickshawMat } from './rickshaw'

/** One shared material for every hero figure: colour lives in the vertices. */
export const figureMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.85 })

const PULL_LEAN = 0.26 // ~15° forward while pulling a rickshaw
const SWING = 0.35

type Props = {
  outfit: Outfit
  /** current speed (0 = idle), read every frame so the walk cycle runs without re-rendering */
  speed?: () => number
  rickshaw?: boolean
  passenger?: boolean
  scale?: number
}

/** Hero figure: ≤ 3 draw calls (upper body + two legs) plus 1 for an optional rickshaw. */
export default function Figure({ outfit, speed, rickshaw, passenger, scale = 1 }: Props) {
  const legL = useRef<Group>(null), legR = useRef<Group>(null), body = useRef<Group>(null)
  const phase = useRef(0)
  const legs = hasLegs(garmentFor(outfit))

  useFrame((_, dt) => {
    const v = speed?.() ?? 0
    const moving = v > 0.05
    phase.current += Math.min(dt, 0.05) * (moving ? 2.6 * Math.max(1, v / 2.2) : 1.2)
    const swing = moving ? Math.sin(phase.current * 3) * SWING : 0
    if (legL.current) legL.current.rotation.x = swing
    if (legR.current) legR.current.rotation.x = -swing
    if (body.current) body.current.position.y = HIP_Y + (moving ? Math.abs(Math.sin(phase.current * 3)) * 0.035 : Math.sin(phase.current) * 0.006)
  })

  return (
    <group scale={scale}>
      {/* upper body pivots at the hip so the puller can lean into the shafts */}
      <group ref={body} position={[0, HIP_Y, 0]} rotation-x={rickshaw ? PULL_LEAN : 0}>
        <mesh geometry={upperGeo(outfit, rickshaw ? 'pull' : 'down')} material={figureMat} position={[0, -HIP_Y, 0]} castShadow />
      </group>
      {legs && <>
        <group ref={legL} position={[-LEG_X, HIP_Y, 0]}><mesh geometry={legGeo(outfit)} material={figureMat} castShadow /></group>
        <group ref={legR} position={[LEG_X, HIP_Y, 0]}><mesh geometry={legGeo(outfit)} material={figureMat} castShadow /></group>
      </>}
      {rickshaw && <mesh geometry={rickshawGeo(passenger)} material={rickshawMat} castShadow />}
    </group>
  )
}
