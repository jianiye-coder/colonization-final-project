import { useRef, useState } from 'react'
import { useFrame } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import { CylinderGeometry, Vector3, type Group } from 'three'
import Figure, { figureMat } from './Figure'
import { merge } from './geo'
import { npcs, type Npc } from '../lib/content'
import { labelLayer, nav } from '../lib/nav'
import { talkedTo, useGame, type Phase } from '../lib/store'

/** In the afternoon Sergeant Rowe joins the end of the police line, clear of the gate. */
const AFTERNOON: Record<string, [number, number]> = { N2: [-22.2, -7.5] }
export const npcPos = (n: Npc, phase: Phase): [number, number] => (phase === 'afternoon' && AFTERNOON[n.id]) || [n.position[0], n.position[1]]

const LABEL_NEAR = 10 // full name tag within this distance, a small dot beyond it

export default function Npcs() {
  return <group userData={{ part: 'npcs' }}>{npcs.map((n) => <NpcActor key={n.id} npc={n} />)}</group>
}

function NpcActor({ npc }: { npc: Npc }) {
  const g = useRef<Group>(null)
  const near = useGame((s) => s.nearest === npc.id)
  const talked = useGame((s) => talkedTo(s.asked).has(npc.id))
  const phase = useGame((s) => s.phase)
  const open = useGame((s) => s.open)
  const [x, z] = npcPos(npc, phase)
  const facingRoad = z < 0 ? 0 : Math.PI
  const [close, setClose] = useState(false)

  useFrame((_, dt) => {
    if (!g.current) return
    const d = Math.hypot(nav.player.x - x, nav.player.z - z)
    if ((d < LABEL_NEAR) !== close) setClose(d < LABEL_NEAR)
    const want = d < 6 && phase !== 'afternoon' ? Math.atan2(nav.player.x - x, nav.player.z - z) : facingRoad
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
        {npc.id === 'N1' && <mesh geometry={STALL} material={figureMat} position={[0.9, 0, 0.3]} castShadow />}
      </group>
      <Html position={[0, 2.5, 0]} center distanceFactor={16} zIndexRange={[5, 0]} portal={labelLayer as React.RefObject<HTMLElement>}>
        <div className={`wlabel${near ? ' is-near' : ''}${talked ? ' is-done' : ''}${close || near ? '' : ' is-far'}`} onClick={() => near && open({ kind: 'dialogue', npc: npc.id })}>
          <b>{npc.name}</b><span>{npc.role.split(',')[0].split(':')[0]}</span>
          {near ? <kbd>E · Talk</kbd> : !talked && <i className="wlabel__dot" />}
        </div>
      </Html>
    </group>
  )
}

const STALL = merge([
  ...[-0.4, 0.4].flatMap((x) => [
    { g: new CylinderGeometry(0.3, 0.26, 0.4, 12), color: '#5a4330', p: [x, 0.3, 0] as [number, number, number] },
    { g: new CylinderGeometry(0.26, 0.26, 0.05, 12), color: '#c58a4a', p: [x, 0.52, 0] as [number, number, number] },
  ]),
  { g: new CylinderGeometry(0.03, 0.03, 1.6, 6), color: '#5a4330', p: [0, 0.9, 0], r: [0, 0, Math.PI / 2] },
])
