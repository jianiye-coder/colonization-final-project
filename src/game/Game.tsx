import { useEffect, useRef } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import type { DirectionalLight } from 'three'
import World from './World'
import Player from './Player'
import Npcs from './Npcs'
import { Crowd, Traffic } from './Life'
import { nav } from '../lib/nav'
import { useGame } from '../lib/store'
import type { Playable } from '../lib/content'

const SKY = { morning: '#e9dcbf', afternoon: '#e8cfa6', done: '#dccdb2' }

export default function Game({ character }: { character: Playable }) {
  const phase = useGame((s) => s.phase)

  useEffect(() => {
    nav.player.set(4, 0, 2); nav.target = null
    const down = (e: KeyboardEvent) => {
      if (e.target instanceof Element && e.target.closest('input, textarea')) return
      const st = useGame.getState()
      if (e.code === 'Escape') { st.close(); return }
      if (e.code === 'KeyE' && !st.panel && st.nearest) {
        st.open(st.nearest === 'kiosk' ? { kind: 'archive', tab: 'cards' } : { kind: 'dialogue', npc: st.nearest })
        return
      }
      if (/^(Key[WASD]|Arrow)/.test(e.code)) { nav.keys.add(e.code); if (!st.panel) e.preventDefault() }
    }
    const up = (e: KeyboardEvent) => nav.keys.delete(e.code)
    const blur = () => nav.keys.clear()
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    window.addEventListener('blur', blur)
    return () => { window.removeEventListener('keydown', down); window.removeEventListener('keyup', up); window.removeEventListener('blur', blur); nav.keys.clear() }
  }, [character.id])

  return (
    <Canvas shadows dpr={[1, 1.75]} camera={{ fov: 34, position: [4, 15, 19], near: 0.5, far: 200 }} className="game-canvas">
      <color attach="background" args={[SKY[phase]]} />
      <fog attach="fog" args={[SKY[phase], 34, 80]} />
      <Lights phase={phase} />
      <World />
      <Traffic />
      <Crowd />
      <Npcs />
      <Player character={character} />
    </Canvas>
  )
}

function Lights({ phase }: { phase: string }) {
  const sun = useRef<DirectionalLight>(null)
  const afternoon = phase !== 'morning'
  const offset = afternoon ? [-22, 16, 12] : [14, 26, 14]
  useFrame(() => {
    const l = sun.current
    if (!l) return
    l.position.set(nav.player.x + offset[0], offset[1], nav.player.z + offset[2])
    l.target.position.set(nav.player.x, 0, nav.player.z)
    l.target.updateMatrixWorld()
  })
  return (
    <>
      <hemisphereLight args={[afternoon ? '#ffe2b8' : '#f6ead0', '#5f5040', afternoon ? 1.0 : 1.2]} />
      <directionalLight ref={sun} castShadow intensity={afternoon ? 2.4 : 2.1} color={afternoon ? '#ffc58a' : '#fff1d8'}
        shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004}
        shadow-camera-left={-34} shadow-camera-right={34} shadow-camera-top={30} shadow-camera-bottom={-30} shadow-camera-far={90} />
    </>
  )
}
