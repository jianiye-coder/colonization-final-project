import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import { Vector3, type Group } from 'three'
import Figure from './Figure'
import { npcs, type Npc } from '../lib/content'
import { nav } from '../lib/nav'
import { talkedTo, useGame } from '../lib/store'

export default function Npcs() {
  return <>{npcs.map((n) => <NpcActor key={n.id} npc={n} />)}</>
}

function NpcActor({ npc }: { npc: Npc }) {
  const g = useRef<Group>(null)
  const near = useGame((s) => s.nearest === npc.id)
  const talked = useGame((s) => talkedTo(s.asked).has(npc.id))
  const open = useGame((s) => s.open)
  const [x, z] = npc.position
  const facingRoad = z < 0 ? 0 : Math.PI

  useFrame((_, dt) => {
    if (!g.current) return
    const d = Math.hypot(nav.player.x - x, nav.player.z - z)
    const want = d < 6 ? Math.atan2(nav.player.x - x, nav.player.z - z) : facingRoad
    let diff = want - g.current.rotation.y
    diff = Math.atan2(Math.sin(diff), Math.cos(diff))
    g.current.rotation.y += diff * Math.min(1, dt * 5)
  })

  const onClick = (e: { stopPropagation: () => void }) => {
    e.stopPropagation()
    if (useGame.getState().panel) return
    if (near) open({ kind: 'dialogue', npc: npc.id })
    else nav.target = new Vector3(x, 0, z + (z < 0 ? 1.6 : -1.6))
  }

  return (
    <group position={[x, 0, z]}>
      <group ref={g} rotation-y={facingRoad} onClick={onClick}>
        <Figure outfit={npc.outfit} />
        {npc.id === 'N1' && <Stall />}
      </group>
      <Html position={[0, 2.7, 0]} center distanceFactor={16} zIndexRange={[5, 0]}>
        <div className={`wlabel${near ? ' is-near' : ''}${talked ? ' is-done' : ''}`} onClick={() => near && open({ kind: 'dialogue', npc: npc.id })}>
          <b>{npc.name}</b><span>{npc.role.split(',')[0].split(':')[0]}</span>
          {near ? <kbd>E · Talk</kbd> : !talked && <i className="wlabel__dot" />}
        </div>
      </Html>
    </group>
  )
}

function Stall() {
  const wood = <meshStandardMaterial color="#5a4330" flatShading />
  return (
    <group position={[0.9, 0, 0.3]}>
      {[-0.4, 0.4].map((x) => (
        <group key={x} position={[x, 0, 0]}>
          <mesh castShadow position={[0, 0.3, 0]}><cylinderGeometry args={[0.3, 0.26, 0.4, 10]} />{wood}</mesh>
          <mesh position={[0, 0.52, 0]}><cylinderGeometry args={[0.26, 0.26, 0.05, 10]} /><meshStandardMaterial color="#c58a4a" flatShading /></mesh>
        </group>
      ))}
      <mesh castShadow position={[0, 0.9, 0]} rotation-z={Math.PI / 2}><cylinderGeometry args={[0.03, 0.03, 1.6]} />{wood}</mesh>
    </group>
  )
}
