import { Canvas } from '@react-three/fiber'
import { EffectComposer, N8AO, ToneMapping, Vignette } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'
import Figure from '../game/Figure'
import { npcs, playable } from '../lib/content'

/**
 * Dev-only contact sheet (#/lineup, #/lineup?zoom=3): every hero figure in a row on the street
 * surface, seen by the gameplay camera (fov 34, ~49° down), at 1:1 distance or zoomed.
 */
export default function Lineup() {
  const zoom = Number(new URLSearchParams(location.search).get('zoom') ?? 1)
  const people = [
    ...playable.map((c) => ({ id: c.id, label: c.name, outfit: c.outfit, rickshaw: c.id === 'C2' })),
    ...npcs.map((n) => ({ id: n.id, label: n.name, outfit: n.outfit, rickshaw: false })),
  ]
  const d = 1 / zoom
  return (
    <div style={{ position: 'fixed', inset: 0, background: '#e9dcbf' }}>
      <Canvas shadows="percentage" camera={{ fov: 34, position: [0, 25 * d, 22 * d + 0.5], near: 0.1, far: 200 }} onCreated={({ camera }) => camera.lookAt(0, 0.9, 0.5)}>
        <color attach="background" args={['#e9dcbf']} />
        <hemisphereLight args={['#f6ead0', '#5f5040', 1.2]} />
        <directionalLight castShadow position={[14, 26, 14]} intensity={2.1} color="#fff1d8" shadow-mapSize={[2048, 2048]} shadow-normalBias={0.025} />
        <mesh rotation-x={-Math.PI / 2} receiveShadow><planeGeometry args={[60, 30]} /><meshStandardMaterial color="#8d8270" /></mesh>
        {people.map((p, i) => (
          <group key={p.id} position={[(i - (people.length - 1) / 2) * 1.6, 0, p.rickshaw ? 1.2 : 0]}>
            <Figure outfit={p.outfit} rickshaw={p.rickshaw} />
          </group>
        ))}
        <EffectComposer multisampling={4} enableNormalPass={false}>
          <N8AO halfRes aoRadius={1.4} distanceFalloff={1} intensity={2.4} color="#3b2a18" quality="medium" />
          <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
          <Vignette offset={0.32} darkness={0.32} />
        </EffectComposer>
      </Canvas>
      <p style={{ position: 'absolute', bottom: 8, left: 12, font: '12px monospace' }}>{people.map((p) => p.label).join(' · ')} · zoom {zoom}×</p>
    </div>
  )
}
