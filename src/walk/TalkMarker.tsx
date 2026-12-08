import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import type { Group } from 'three'
import { chen, fp } from './scene'
import { WU } from './lyle'

/**
 * Who you are meant to speak to, marked over their head with the E key (player feedback: "I looked for ages and
 * couldn't find him"): Chen Liang on Zhou's morning, Mr. Wu at his shop on Lyle's. Seen from anywhere, through the
 * crowd and the shop fronts, and gone once you are close enough for the "E Speak to…" prompt to take over.
 */
const HEAD = 2.08 // m above the ground: just over a head and a hat
export default function TalkMarker({ who, near }: { who: 'chen' | 'wu' | null; near: boolean }) {
  const g = useRef<Group>(null)
  const el = useRef<HTMLDivElement>(null)
  useFrame(({ clock }) => {
    if (!g.current || !who) return
    const x = who === 'chen' ? chen.pos.x : WU.x, z = who === 'chen' ? chen.pos.z : WU.z
    const y = (who === 'chen' ? chen.pos.y : 0.12) + HEAD + Math.sin(clock.elapsedTime * 2.4) * 0.05 // a slow bob, so it reads as a marker
    g.current.position.set(x, y, z)
    // a little smaller far away, never too small to see
    const d = Math.hypot(fp.pos.x - x, fp.pos.z - z)
    if (el.current) el.current.style.transform = `scale(${Math.max(0.7, Math.min(1, 9 / Math.max(d, 1)))})`
  })
  if (!who) return null
  return (
    <group ref={g}>
      <Html center zIndexRange={[5, 0]} style={{ pointerEvents: 'none' }}>
        <div ref={el} className={`walk__mark${near ? ' is-near' : ''}`} aria-hidden><kbd>E</kbd></div>
      </Html>
    </group>
  )
}
