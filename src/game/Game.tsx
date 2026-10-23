import { useEffect, useRef } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { EffectComposer, N8AO, ToneMapping, Vignette } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'
import { Matrix4, Vector3, type DirectionalLight } from 'three'
import World from './World'
import Player from './Player'
import Npcs from './Npcs'
import { Traffic } from './Life'
import { Crowd } from './Crowd'
import Harness from './Harness'
import { nav } from '../lib/nav'
import { useGame } from '../lib/store'
import type { Playable } from '../lib/content'

const SKY = { morning: '#e9dcbf', afternoon: '#e8cfa6', done: '#dccdb2' }
const DEBUG = new Set((new URLSearchParams(location.search).get('debug') ?? '').split(','))

export default function Game({ character }: { character: Playable }) {
  const phase = useGame((s) => s.phase)

  useEffect(() => {
    nav.player.set(4, 0, 6.2); nav.target = null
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
    <Canvas shadows="percentage" dpr={[1, 1.75]} camera={{ fov: 34, position: [4, 25, 28], near: 0.5, far: 200 }} className="game-canvas">
      <color attach="background" args={[SKY[phase]]} />
      <fog attach="fog" args={[SKY[phase], 38, 85]} />
      <Lights phase={phase} />
      <World />
      <Traffic />
      <Crowd />
      <Npcs />
      <Player character={character} />
      {!DEBUG.has('nofx') && (
        <EffectComposer multisampling={4} enableNormalPass={false}>
          {/* contact darkening is the single biggest "miniature diorama" cue */}
          <N8AO halfRes aoRadius={1.4} distanceFalloff={1} intensity={2.4} color="#3b2a18" quality="medium" />
          {/* the composer bypasses the renderer's ACES, so reproduce it to keep the sepia palette */}
          <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
          <Vignette offset={0.32} darkness={0.32} />
        </EffectComposer>
      )}
      {import.meta.env.DEV && <Harness />}
    </Canvas>
  )
}

// Shadow camera: tight around the view (the shadow pass was 61% of all draw calls),
// snapped to whole shadow texels in light space so it doesn't shimmer while walking.
const SHADOW = { half: 24, halfY: 18, size: 2048 }
const lightView = new Matrix4(), inv = new Matrix4(), c = new Vector3(), up = new Vector3(0, 1, 0), zero = new Vector3()

export function Lights({ phase }: { phase: string }) {
  const sun = useRef<DirectionalLight>(null)
  const afternoon = phase !== 'morning'
  const offset = afternoon ? new Vector3(-22, 16, 12) : new Vector3(14, 26, 14)
  useFrame(() => {
    const l = sun.current
    if (!l) return
    // centre the frustum a little north of the player (that's where the camera looks)
    c.set(nav.player.x, 0, nav.player.z - 4)
    lightView.lookAt(zero, offset.clone().negate(), up)
    inv.copy(lightView).invert()
    c.applyMatrix4(inv)
    const tx = (SHADOW.half * 2) / SHADOW.size, ty = (SHADOW.halfY * 2) / SHADOW.size
    c.x = Math.round(c.x / tx) * tx
    c.y = Math.round(c.y / ty) * ty
    c.applyMatrix4(lightView)
    l.position.copy(c).add(offset)
    l.target.position.copy(c)
    l.target.updateMatrixWorld()
  })
  return (
    <>
      <hemisphereLight args={[afternoon ? '#ffe2b8' : '#f6ead0', '#5f5040', afternoon ? 1.0 : 1.2]} />
      <directionalLight ref={sun} castShadow intensity={afternoon ? 2.4 : 2.1} color={afternoon ? '#ffc58a' : '#fff1d8'}
        shadow-mapSize={[SHADOW.size, SHADOW.size]} shadow-bias={-0.0002} shadow-normalBias={0.025}
        shadow-camera-left={-SHADOW.half} shadow-camera-right={SHADOW.half} shadow-camera-top={SHADOW.halfY} shadow-camera-bottom={-SHADOW.halfY}
        shadow-camera-near={1} shadow-camera-far={80} />
    </>
  )
}
