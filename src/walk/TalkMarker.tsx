import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import type { Group } from 'three'
import { chen, fp } from './scene'
import { ROWE_GATE, WU } from './lyle'
import { story } from './day'

/**
 * Who you are meant to speak to, marked over their head with the E key (or a plain marker over the sergeant on
 * Lyle's afternoon, who hears you when you walk up) (player feedback: "I looked for ages and
 * couldn't find him"): Chen Liang on Zhou's morning, Mr. Wu at his shop on Lyle's. Seen from anywhere, through the
 * crowd and the shop fronts, and gone once you are close enough for the "E Speak to…" prompt to take over.
 */
const HEAD = 2.08 // m above the ground: just over a head and a hat
export default function TalkMarker({ who, near }: { who: 'chen' | 'wu' | 'rowe' | 'cart' | null; near: boolean }) {
  const g = useRef<Group>(null)
  const el = useRef<HTMLDivElement>(null)
  useFrame(({ clock }) => {
    if (!g.current || !who) return
    // cart: Bhag's morning, the rickshaw coming up to his corner (marked over its passenger)
    const at = who === 'chen' ? chen.pos : who === 'rowe' ? ROWE_GATE : who === 'cart' ? story.cart.seat : WU
    const x = at.x, z = at.z
    const base = who === 'chen' ? chen.pos.y : who === 'cart' ? story.cart.seat.y - 0.75 : 0.12
    const y = base + HEAD + Math.sin(clock.elapsedTime * 2.4) * 0.05 // a slow bob, so it reads as a marker
    g.current.position.set(x, y, z)
    // a little smaller far away, never too small to see
    const d = Math.hypot(fp.pos.x - x, fp.pos.z - z)
    if (el.current) el.current.style.transform = `scale(${Math.max(0.7, Math.min(1, 9 / Math.max(d, 1)))})`
  })
  if (!who) return null
  return (
    <group ref={g}>
      <Html center zIndexRange={[5, 0]} style={{ pointerEvents: 'none' }}>
        {/* an exclamation mark over whoever the task sends you to, on all three days (Jenny); E shows in the prompt when you are close */}
        <div ref={el} className={`walk__mark${near ? ' is-near' : ''}`} aria-hidden><kbd>!</kbd></div>
      </Html>
    </group>
  )
}
