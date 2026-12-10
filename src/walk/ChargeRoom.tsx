import { useEffect, useMemo } from 'react'
import { useFrame } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js'
import { AnimationMixer, LoopRepeat, type Mesh, type Object3D } from 'three'
import { Box, canvasTex } from './Office'
import { modelUrl } from './PopulationCast'

/**
 * Bhag Singh's evening: "Evening, in the charge room. Sergeant Rowe puts a typed sheet in front of you, and a pen
 * beside it." A whitewashed room at Louza Police Station (a set of its own, high over the station, drawn only for
 * this scene): the charge desk with the typed statement, a pen and an inkwell, a notice board, a clock at a little
 * after seven, a barred window onto the dusk, a bench, a hanging lamp; Sergeant Rowe behind the desk.
 * The statement itself is shown over it by WalkPage, as before.
 */
export const CHARGE = { floor: 30, x0: -19.5, x1: -14.5, z0: -18.5, z1: -14.3, h: 3.3 }
export const CHARGE_STAND = { x: -17.0, z: -15.4, eye: 1.62 } // you, at the desk, facing north (yaw 0)
const ROWE = { x: -17.0, z: -17.05, yaw: 0 } // behind the desk, facing you (south: yaw 0 faces +z)

const LIME = '#e2dccb', DADO = '#33463a', FLOOR = '#5b5146', WOOD = '#3f2c1d'

function Rowe() {
  const gltf = useGLTF(modelUrl('rowe')) // a European face (the street's Rowe wore the Chinese constable's)
  const { scene, mixer } = useMemo(() => {
    const s = cloneSkinned(gltf.scene) as Object3D
    s.traverse((o) => { const m = o as Mesh; if (m.isMesh) { m.castShadow = true; m.frustumCulled = false; if (/_lod1$/.test(m.name)) m.visible = false } })
    const mx = new AnimationMixer(s)
    const clip = gltf.animations.find((c) => c.name === 'AtEase') ?? gltf.animations.find((c) => c.name === 'Watch') ?? gltf.animations[0]
    if (clip) { const a = mx.clipAction(clip); a.setLoop(LoopRepeat, Infinity); a.play() }
    return { scene: s, mixer: mx }
  }, [gltf])
  useEffect(() => () => { mixer.stopAllAction() }, [mixer])
  useFrame((_, dt) => mixer.update(Math.min(dt, 0.05)))
  return <primitive object={scene} position={[ROWE.x, CHARGE.floor, ROWE.z]} rotation-y={ROWE.yaw} />
}

export default function ChargeRoom({ on }: { on: boolean }) {
  const { x0, x1, z0, z1, h } = CHARGE
  const y = CHARGE.floor
  const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, w = x1 - x0, d = z1 - z0
  const clock = useMemo(() => canvasTex(256, 256, (g) => {
    g.fillStyle = '#f1ead6'; g.beginPath(); g.arc(128, 128, 120, 0, Math.PI * 2); g.fill()
    g.strokeStyle = '#2b2118'; g.lineWidth = 6; g.stroke()
    g.fillStyle = '#2b2118'; g.font = 'bold 26px Georgia, serif'; g.textAlign = 'center'; g.textBaseline = 'middle'
    ;['XII', 'III', 'VI', 'IX'].forEach((n, i) => { const a = (i * Math.PI) / 2; g.fillText(n, 128 + Math.sin(a) * 92, 128 - Math.cos(a) * 92) })
    const hour = 7.2, ha = ((hour % 12) / 12) * Math.PI * 2, ma = (hour % 1) * Math.PI * 2
    g.lineCap = 'round'; g.lineWidth = 7; g.beginPath(); g.moveTo(128, 128); g.lineTo(128 + Math.sin(ha) * 62, 128 - Math.cos(ha) * 62); g.stroke()
    g.lineWidth = 4; g.beginPath(); g.moveTo(128, 128); g.lineTo(128 + Math.sin(ma) * 92, 128 - Math.cos(ma) * 92); g.stroke()
  }), [])
  const notices = useMemo(() => canvasTex(512, 320, (g) => {
    g.fillStyle = '#4a3a2a'; g.fillRect(0, 0, 512, 320)
    const sheets: [number, number, number, number, string][] = [[18, 16, 150, 200, 'SHANGHAI MUNICIPAL POLICE'], [182, 28, 140, 130, 'NOTICE'], [336, 14, 158, 210, 'WANTED'], [190, 172, 130, 132, 'ORDERS'], [24, 230, 140, 76, '']]
    for (const [x, yy, ww, hh, t] of sheets) {
      g.fillStyle = '#ece4cf'; g.fillRect(x, yy, ww, hh)
      g.fillStyle = '#2b2118'; g.font = 'bold 12px Georgia, serif'; g.textAlign = 'center'; if (t) g.fillText(t, x + ww / 2, yy + 22)
      g.fillStyle = 'rgba(40,32,25,0.5)'
      for (let k = 0; k < Math.floor((hh - 40) / 12); k++) g.fillRect(x + 12, yy + 36 + k * 12, ww - 24 - ((k * 23) % 30), 2)
    }
  }), [])
  const statement = useMemo(() => canvasTex(256, 330, (g) => {
    g.fillStyle = '#f2ecdc'; g.fillRect(0, 0, 256, 330)
    g.fillStyle = 'rgba(30,26,22,0.75)'
    for (let k = 0; k < 11; k++) g.fillRect(22, 40 + k * 14, 200 - ((k * 31) % 50), 2)
    g.fillRect(22, 290, 120, 1)
  }), [])
  if (!on) return null
  return (
    <group userData={{ part: 'chargeroom' }}>
      {/* a lamp hung over the desk, and what dusk still comes in at the window */}
      <pointLight position={[cx, y + h - 0.6, -16.3]} intensity={22} distance={9} decay={1.4} color="#ffd9a0" />
      <pointLight position={[-15.45, y + 2.15, z0 + 0.25]} intensity={3} distance={4.5} color="#b2c5db" />
      <hemisphereLight args={['#6a7080', '#1f1a14', 0.3]} />
      <mesh position={[cx, y + h - 0.55, -16.3]}><cylinderGeometry args={[0.02, 0.25, 0.16, 16, 1, true]} /><meshStandardMaterial color="#2a3a30" side={2} roughness={0.5} /></mesh>
      <mesh position={[cx, y + h - 0.6, -16.3]}><sphereGeometry args={[0.05, 10, 8]} /><meshBasicMaterial color="#ffe6b0" /></mesh>
      <mesh position={[cx, y + h - 0.25, -16.3]}><cylinderGeometry args={[0.005, 0.005, 0.5, 4]} /><meshStandardMaterial color="#111" /></mesh>
      {/* floor, ceiling, whitewashed walls over a dark green dado */}
      <Box p={[cx, y - 0.05, cz]} s={[w, 0.1, d]} c={FLOOR} r={0.8} />
      <Box p={[cx, y + h + 0.05, cz]} s={[w, 0.1, d]} c="#d9d3c2" />
      <Box p={[x0 - 0.05, y + h / 2, cz]} s={[0.1, h, d]} c={LIME} />
      <Box p={[x1 + 0.05, y + h / 2, cz]} s={[0.1, h, d]} c={LIME} />
      <Box p={[cx, y + h / 2, z1 + 0.05]} s={[w, h, 0.1]} c={LIME} />
      {/* the north wall, with a barred window high in it (x -16.0 … -14.9, sill 1.6) */}
      <Box p={[(x0 - 16.0) / 2, y + h / 2, z0 - 0.05]} s={[-16.0 - x0, h, 0.1]} c={LIME} />
      <Box p={[(-14.9 + x1) / 2, y + h / 2, z0 - 0.05]} s={[x1 + 14.9, h, 0.1]} c={LIME} />
      <Box p={[-15.45, y + 0.8, z0 - 0.05]} s={[1.1, 1.6, 0.1]} c={LIME} />
      <Box p={[-15.45, y + (2.8 + h) / 2, z0 - 0.05]} s={[1.1, h - 2.8, 0.1]} c={LIME} />
      <mesh position={[-15.45, y + 2.2, z0 - 0.3]}><planeGeometry args={[1.6, 1.6]} /><meshBasicMaterial color="#4a5468" /></mesh>
      {/* its frame and bars */}
      {[[-15.45, 1.6, 1.16, 0.06], [-15.45, 2.8, 1.16, 0.06]].map(([fx, fy, fw, fh]) => <Box key={fy} p={[fx, y + fy, z0 + 0.03]} s={[fw, fh, 0.08]} c="#e8e3d4" r={0.6} />)}
      {[-16.0, -14.9].map((fx) => <Box key={fx} p={[fx, y + 2.2, z0 + 0.03]} s={[0.06, 1.26, 0.08]} c="#e8e3d4" r={0.6} />)}
      {[-15.75, -15.55, -15.35, -15.15].map((bx) => <Box key={bx} p={[bx, y + 2.2, z0 + 0.02]} s={[0.022, 1.2, 0.022]} c="#141414" r={0.4} />)}
      {[[cx, y + 0.6, z1 - 0.01, w, 1.2, 0.03], [x0 + 0.01, y + 0.6, cz, 0.03, 1.2, d], [x1 - 0.01, y + 0.6, cz, 0.03, 1.2, d], [cx, y + 0.6, z0 + 0.01, w, 1.2, 0.03]].map(([px, py, pz, sx, sy, sz], i) => (
        <Box key={i} p={[px, py, pz]} s={[sx, sy, sz]} c={DADO} r={0.6} />
      ))}
      {/* the charge desk: a high counter with a sloped top, the typed statement, a pen and an inkwell */}
      <Box p={[-17.0, y + 0.52, -16.25]} s={[2.0, 1.04, 0.7]} c={WOOD} r={0.55} />
      <Box p={[-17.0, y + 1.07, -16.2]} s={[2.1, 0.05, 0.8]} c="#4c3624" r={0.45} />
      <mesh position={[-17.0, y + 1.1, -15.98]} rotation={[-Math.PI / 2, 0, 0.04]} receiveShadow>
        <planeGeometry args={[0.21, 0.28]} />
        <meshStandardMaterial map={statement} roughness={0.9} />
      </mesh>
      <mesh position={[-16.8, y + 1.105, -15.95]} rotation={[Math.PI / 2, 0, 0.6]} castShadow><cylinderGeometry args={[0.006, 0.006, 0.15, 8]} /><meshStandardMaterial color="#121212" roughness={0.3} /></mesh>
      <mesh position={[-16.6, y + 1.12, -16.15]} castShadow><cylinderGeometry args={[0.03, 0.035, 0.05, 12]} /><meshStandardMaterial color="#1b1f2a" roughness={0.2} /></mesh>
      {/* the notice board, the clock, a bench along the west wall */}
      <mesh position={[-18.6, y + 1.9, z0 + 0.02]}><planeGeometry args={[1.4, 0.88]} /><meshStandardMaterial map={notices} roughness={0.9} /></mesh>
      <mesh position={[-17.0, y + 2.6, z0 + 0.02]}><circleGeometry args={[0.18, 32]} /><meshStandardMaterial map={clock} roughness={0.6} /></mesh>
      <Box p={[x0 + 0.25, y + 0.45, -15.6]} s={[0.4, 0.05, 1.8]} c={WOOD} r={0.6} />
      {[-16.3, -14.9].map((bz) => <Box key={bz} p={[x0 + 0.25, y + 0.22, bz]} s={[0.36, 0.44, 0.05]} c={WOOD} r={0.6} />)}
      <Rowe />
    </group>
  )
}
