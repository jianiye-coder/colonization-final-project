import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Vector3, type Group } from 'three'
import Figure from './Figure'
import { BOUNDS, KIOSK, STATION, nav } from '../lib/nav'
import { npcs, type Playable } from '../lib/content'
import { useGame } from '../lib/store'

const SPEED = 6.5
const CAM = new Vector3(0, 25, 22)
const LOOK_AHEAD = 5.5 // look slightly north so the façades stay in frame
const tmp = new Vector3()

export default function Player({ character }: { character: Playable }) {
  const g = useRef<Group>(null)
  const speed = useRef(0)
  const heading = useRef(0)
  const triggered = useRef(false)

  useFrame(({ camera }, rawDt) => {
    const dt = Math.min(rawDt, 0.05)
    const st = useGame.getState()
    const p = nav.player
    let dx = 0, dz = 0
    if (!st.panel) {
      const k = nav.keys
      if (k.has('KeyW') || k.has('ArrowUp')) dz -= 1
      if (k.has('KeyS') || k.has('ArrowDown')) dz += 1
      if (k.has('KeyA') || k.has('ArrowLeft')) dx -= 1
      if (k.has('KeyD') || k.has('ArrowRight')) dx += 1
      if (dx || dz) nav.target = null
      else if (nav.target) {
        tmp.subVectors(nav.target, p).setY(0)
        if (tmp.length() < 0.15) nav.target = null
        else { dx = tmp.x; dz = tmp.z }
      }
    }
    const len = Math.hypot(dx, dz)
    speed.current = len ? SPEED : 0
    if (len) {
      p.x += (dx / len) * SPEED * dt
      p.z += (dz / len) * SPEED * dt
      heading.current = Math.atan2(dx, dz)
    }
    // keep to the street and out of people
    p.x = Math.max(-BOUNDS.x, Math.min(BOUNDS.x, p.x))
    p.z = Math.max(-BOUNDS.z, Math.min(BOUNDS.z, p.z))
    for (const n of npcs) {
      tmp.set(p.x - n.position[0], 0, p.z - n.position[1])
      const d = tmp.length()
      if (d < 0.9 && d > 0) p.addScaledVector(tmp.normalize(), 0.9 - d)
    }

    if (g.current) {
      g.current.position.copy(p)
      const cur = g.current.rotation.y
      let diff = heading.current - cur
      diff = Math.atan2(Math.sin(diff), Math.cos(diff))
      g.current.rotation.y = cur + diff * Math.min(1, dt * 12)
    }
    camera.position.lerp(tmp.copy(p).add(CAM), 1 - Math.exp(-dt * 4))
    camera.lookAt(camera.position.x, 0, camera.position.z - CAM.z - LOOK_AHEAD)

    // what can be interacted with from here?
    let near: string | null = null, best = 2.6
    for (const n of npcs) {
      const d = Math.hypot(p.x - n.position[0], p.z - n.position[1])
      if (d < best) { best = d; near = n.id }
    }
    if (Math.hypot(p.x - KIOSK.x, p.z - KIOSK.z) < 2.4) near = 'kiosk'
    st.setNearest(near)

    // afternoon: walking up to Louza Station opens the scenario
    const atStation = Math.hypot(p.x - STATION.x, p.z - STATION.z) < STATION.r
    if (st.phase === 'afternoon' && atStation && !st.panel && !triggered.current) {
      triggered.current = true
      nav.target = null
      st.open({ kind: 'scenario' })
    }
    if (!atStation) triggered.current = false
  })

  return (
    <group ref={g}>
      <Figure outfit={character.outfit} speed={() => speed.current} rickshaw={character.id === 'C2'} />
      <mesh rotation-x={-Math.PI / 2} position={[0, 0.03, 0]}>
        <ringGeometry args={[0.55, 0.68, 24]} />
        <meshBasicMaterial color="#9b3b22" transparent opacity={0.8} />
      </mesh>
    </group>
  )
}
