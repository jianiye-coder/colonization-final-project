import { useMemo } from 'react'
import { CanvasTexture, SRGBColorSpace } from 'three'

/**
 * Edward Lyle's office at noon ("Noon, in your office on the second floor. The window is open on Nanking Road"):
 * a room over the Lyle, Gresham & Co. building (World.tsx, x 14…30 on the south side, 12 m high): set just above its
 * roof, because the street's building volumes are not empty inside (from within one the window looked onto black).
 * Its north wall has an open sash window onto the real street below. You sit at the desk facing the window;
 * Mr. Chen stands by the desk (Story.tsx puts him there in the 'office' stage). In the evening (`evening`) the
 * window darkens to dusk and a desk lamp lights the room.
 */
export const OFFICE = { floor: 12.25, x0: 23.3, x1: 28.7, z0: 8.75, z1: 12.8, h: 3.1 }
export const OFFICE_SEAT = { x: 26.0, z: 12.05, eye: 1.22 } // seated at the desk, facing north (yaw 0)
export const MR_CHEN_OFFICE = { x: 25.0, z: 10.2 }
const WIN = { x0: 25.25, x1: 26.75, sill: 0.82, top: 2.75 }

const PLASTER = '#d6ccb4', DADO = '#5b3f2a', FLOOR = '#4a3322', WOOD = '#3b281b', FRAME = '#efe9da'

export function canvasTex(w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) {
  const c = document.createElement('canvas')
  c.width = w; c.height = h
  draw(c.getContext('2d')!)
  const t = new CanvasTexture(c)
  t.colorSpace = SRGBColorSpace
  return t
}

export function Box({ p, s, c, r = 0.85 }: { p: [number, number, number]; s: [number, number, number]; c: string; r?: number }) {
  return (
    <mesh position={p} castShadow receiveShadow>
      <boxGeometry args={s} />
      <meshStandardMaterial color={c} roughness={r} />
    </mesh>
  )
}

export default function Office({ on, evening = false }: { on: boolean; evening?: boolean }) {
  const { x0, x1, z0, z1, h } = OFFICE
  const y = OFFICE.floor
  const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, w = x1 - x0, d = z1 - z0
  // the clock at noon, and the calendar on Saturday, 30 May 1925
  const clock = useMemo(() => canvasTex(256, 256, (g) => {
    const hour = evening ? 8.7 : 12.05 // noon; in the evening, twenty to nine
    g.fillStyle = '#f1ead6'; g.beginPath(); g.arc(128, 128, 120, 0, Math.PI * 2); g.fill()
    g.strokeStyle = '#2b2118'; g.lineWidth = 6; g.stroke()
    g.fillStyle = '#2b2118'; g.font = 'bold 26px Georgia, serif'; g.textAlign = 'center'; g.textBaseline = 'middle'
    ;['XII', 'III', 'VI', 'IX'].forEach((n, i) => { const a = (i * Math.PI) / 2; g.fillText(n, 128 + Math.sin(a) * 92, 128 - Math.cos(a) * 92) })
    const ha = ((hour % 12) / 12) * Math.PI * 2, ma = ((hour % 1) * 60 / 60) * Math.PI * 2
    g.lineCap = 'round'; g.lineWidth = 7; g.beginPath(); g.moveTo(128, 128); g.lineTo(128 + Math.sin(ha) * 62, 128 - Math.cos(ha) * 62); g.stroke()
    g.lineWidth = 4; g.beginPath(); g.moveTo(128, 128); g.lineTo(128 + Math.sin(ma) * 92, 128 - Math.cos(ma) * 92); g.stroke()
  }), [evening])
  const calendar = useMemo(() => canvasTex(256, 360, (g) => {
    g.fillStyle = '#f3eedf'; g.fillRect(0, 0, 256, 360)
    g.fillStyle = '#7a2a20'; g.fillRect(0, 0, 256, 70)
    g.fillStyle = '#f3eedf'; g.font = 'bold 34px Georgia, serif'; g.textAlign = 'center'; g.fillText('MAY 1925', 128, 48)
    g.fillStyle = '#2b2118'; g.font = 'bold 150px Georgia, serif'; g.fillText('30', 128, 230)
    g.font = '30px Georgia, serif'; g.fillText('SATURDAY', 128, 300)
    g.font = '16px Georgia, serif'; g.fillStyle = '#6b5d4c'; g.fillText('LYLE, GRESHAM & CO.', 128, 340)
  }), [])
  const papers = useMemo(() => canvasTex(256, 320, (g) => {
    g.fillStyle = '#f2ecdc'; g.fillRect(0, 0, 256, 320)
    g.fillStyle = '#3a3128'; g.font = 'bold 15px Georgia, serif'; g.fillText('PIECE GOODS · MAY', 22, 34)
    g.fillStyle = 'rgba(40,32,25,0.55)'
    for (let i = 0; i < 15; i++) { g.fillRect(22, 56 + i * 16, 130 + ((i * 37) % 70), 2); g.fillRect(200, 56 + i * 16, 34, 2) }
  }), [])
  if (!on) return null
  return (
    <group userData={{ part: 'office' }}>
      {/* the room's own light: at noon a ceiling lamp and the daylight from the window; in the evening the desk lamp */}
      {!evening && <pointLight position={[cx, y + h - 0.4, cz + 0.6]} intensity={26} distance={10} decay={1.4} color="#ffe6c4" />}
      {!evening && <pointLight position={[(WIN.x0 + WIN.x1) / 2, y + 1.9, z0 + 0.7]} intensity={20} distance={7} decay={1.4} color="#fff5e6" />}
      <pointLight position={[26.58, y + 1.12, 10.42]} intensity={evening ? 16 : 2} distance={evening ? 7 : 2} decay={1.5} color="#ffcf8a" />
      <hemisphereLight args={evening ? ['#5a6070', '#1c150f', 0.18] : ['#f4eadb', '#3a2c20', 0.75]} />
      {/* dusk over Nanking Road, outside the window */}
      {evening && (
        <mesh position={[(WIN.x0 + WIN.x1) / 2, y + 1.8, z0 - 0.35]}>
          <planeGeometry args={[3.2, 3.2]} />
          <meshBasicMaterial color="#141a28" transparent opacity={0.84} depthWrite={false} />
        </mesh>
      )}
      {/* a green-shaded desk lamp */}
      <group position={[26.58, y + 0.785, 10.42]}>
        <mesh position={[0, 0.015, 0]} castShadow><cylinderGeometry args={[0.07, 0.08, 0.03, 16]} /><meshStandardMaterial color="#8a6a32" roughness={0.3} metalness={0.6} /></mesh>
        <mesh position={[0, 0.17, 0]} castShadow><cylinderGeometry args={[0.01, 0.01, 0.3, 8]} /><meshStandardMaterial color="#8a6a32" roughness={0.3} metalness={0.6} /></mesh>
        <mesh position={[0, 0.33, 0]} rotation={[0, 0, Math.PI / 2]} castShadow><cylinderGeometry args={[0.07, 0.07, 0.3, 16, 1, true, 0, Math.PI]} /><meshStandardMaterial color="#1f5a3a" roughness={0.35} side={2} emissive={evening ? '#2c6b44' : '#000000'} emissiveIntensity={evening ? 0.6 : 0} /></mesh>
      </group>
      {/* floor, ceiling, walls (the north wall framed round the window) */}
      <Box p={[cx, y - 0.05, cz]} s={[w, 0.1, d]} c={FLOOR} r={0.7} />
      <Box p={[cx, y + h + 0.05, cz]} s={[w, 0.1, d]} c="#e4ddcb" />
      <Box p={[x0 - 0.05, y + h / 2, cz]} s={[0.1, h, d]} c={PLASTER} />
      <Box p={[x1 + 0.05, y + h / 2, cz]} s={[0.1, h, d]} c={PLASTER} />
      <Box p={[cx, y + h / 2, z1 + 0.05]} s={[w, h, 0.1]} c={PLASTER} />
      <Box p={[(x0 + WIN.x0) / 2, y + h / 2, z0 - 0.05]} s={[WIN.x0 - x0, h, 0.1]} c={PLASTER} />
      <Box p={[(WIN.x1 + x1) / 2, y + h / 2, z0 - 0.05]} s={[x1 - WIN.x1, h, 0.1]} c={PLASTER} />
      <Box p={[(WIN.x0 + WIN.x1) / 2, y + WIN.sill / 2, z0 - 0.05]} s={[WIN.x1 - WIN.x0, WIN.sill, 0.1]} c={PLASTER} />
      <Box p={[(WIN.x0 + WIN.x1) / 2, y + (WIN.top + h) / 2, z0 - 0.05]} s={[WIN.x1 - WIN.x0, h - WIN.top, 0.1]} c={PLASTER} />
      {/* dark wood dado round the walls */}
      <Box p={[x0 + 0.01, y + 0.5, cz]} s={[0.04, 1.0, d]} c={DADO} r={0.6} />
      <Box p={[x1 - 0.01, y + 0.5, cz]} s={[0.04, 1.0, d]} c={DADO} r={0.6} />
      <Box p={[cx, y + 0.5, z1 - 0.01]} s={[w, 1.0, 0.04]} c={DADO} r={0.6} />
      <Box p={[(x0 + WIN.x0) / 2, y + 0.5, z0 + 0.01]} s={[WIN.x0 - x0, 1.0, 0.04]} c={DADO} r={0.6} />
      <Box p={[(WIN.x1 + x1) / 2, y + 0.5, z0 + 0.01]} s={[x1 - WIN.x1, 1.0, 0.04]} c={DADO} r={0.6} />
      {/* the sash window, its lower sash raised (open on Nanking Road) */}
      {[WIN.x0 + 0.03, WIN.x1 - 0.03].map((x) => <Box key={x} p={[x, y + (WIN.sill + WIN.top) / 2, z0 + 0.02]} s={[0.06, WIN.top - WIN.sill, 0.08]} c={FRAME} r={0.6} />)}
      <Box p={[(WIN.x0 + WIN.x1) / 2, y + WIN.top - 0.03, z0 + 0.02]} s={[WIN.x1 - WIN.x0, 0.06, 0.08]} c={FRAME} r={0.6} />
      <Box p={[(WIN.x0 + WIN.x1) / 2, y + WIN.sill + 0.03, z0 + 0.05]} s={[WIN.x1 - WIN.x0 + 0.12, 0.05, 0.16]} c={FRAME} r={0.6} />
      <Box p={[(WIN.x0 + WIN.x1) / 2, y + 2.05, z0 + 0.03]} s={[WIN.x1 - WIN.x0, 0.05, 0.05]} c={FRAME} r={0.6} />
      <Box p={[(WIN.x0 + WIN.x1) / 2, y + 2.4, z0 + 0.03]} s={[0.035, 0.7, 0.04]} c={FRAME} r={0.6} />
      {/* the desk, facing the window: top, two pedestals, a green blotter, the comprador's figures, a ledger, an
          inkstand and a candlestick telephone */}
      <Box p={[26.0, y + 0.76, 10.55]} s={[1.6, 0.05, 0.85]} c={WOOD} r={0.45} />
      <Box p={[25.45, y + 0.37, 10.55]} s={[0.45, 0.74, 0.8]} c={WOOD} r={0.55} />
      <Box p={[26.55, y + 0.37, 10.55]} s={[0.45, 0.74, 0.8]} c={WOOD} r={0.55} />
      <Box p={[26.0, y + 0.79, 10.7]} s={[0.62, 0.006, 0.42]} c="#2f4a3a" r={0.9} />
      <mesh position={[26.05, y + 0.795, 10.72]} rotation={[-Math.PI / 2, 0, 0.08]} receiveShadow>
        <planeGeometry args={[0.21, 0.27]} />
        <meshStandardMaterial map={papers} roughness={0.9} />
      </mesh>
      <Box p={[25.5, y + 0.81, 10.45]} s={[0.26, 0.05, 0.34]} c="#5a2320" r={0.6} />
      <Box p={[25.5, y + 0.84, 10.45]} s={[0.25, 0.012, 0.33]} c="#e8e0cc" r={0.9} />
      <Box p={[26.45, y + 0.81, 10.35]} s={[0.22, 0.04, 0.12]} c="#2a221c" r={0.4} />
      <mesh position={[26.42, y + 0.85, 10.35]} castShadow><cylinderGeometry args={[0.025, 0.025, 0.05, 12]} /><meshStandardMaterial color="#1a1612" roughness={0.3} /></mesh>
      <group position={[25.42, y + 0.785, 10.78]}>
        <mesh position={[0, 0.01, 0]} castShadow><cylinderGeometry args={[0.06, 0.07, 0.02, 16]} /><meshStandardMaterial color="#141210" roughness={0.35} metalness={0.2} /></mesh>
        <mesh position={[0, 0.16, 0]} castShadow><cylinderGeometry args={[0.012, 0.016, 0.28, 10]} /><meshStandardMaterial color="#141210" roughness={0.35} metalness={0.2} /></mesh>
        <mesh position={[0, 0.31, 0]} castShadow><cylinderGeometry args={[0.03, 0.02, 0.04, 12]} /><meshStandardMaterial color="#141210" roughness={0.35} metalness={0.2} /></mesh>
        <mesh position={[0.05, 0.2, 0]} rotation={[0, 0, 0.3]} castShadow><cylinderGeometry args={[0.012, 0.02, 0.12, 10]} /><meshStandardMaterial color="#141210" roughness={0.35} metalness={0.2} /></mesh>
      </group>
      {/* a wall clock at noon, left of the window; the firm's calendar, right of it */}
      <mesh position={[24.25, y + 2.25, z0 + 0.02]}><circleGeometry args={[0.2, 32]} /><meshStandardMaterial map={clock} roughness={0.6} /></mesh>
      <mesh position={[27.7, y + 1.55, z0 + 0.02]}><planeGeometry args={[0.32, 0.45]} /><meshStandardMaterial map={calendar} roughness={0.9} /></mesh>
      {/* ledgers on shelves along the west wall; a filing cabinet in the north-east corner; a hat stand */}
      {[0.9, 1.35, 1.8].map((sy) => <Box key={sy} p={[x0 + 0.2, y + sy, 11.4]} s={[0.36, 0.03, 1.6]} c={WOOD} r={0.6} />)}
      {[0.9, 1.35, 1.8].flatMap((sy, k) => Array.from({ length: 9 }, (_, i) => (
        <Box key={`${k}-${i}`} p={[x0 + 0.2, y + sy + 0.16, 10.75 + i * 0.15]} s={[0.26, 0.3, 0.1]} c={['#5a2320', '#2e3b2c', '#3b2c22', '#6b4a2a'][(i + k) % 4]} r={0.7} />
      )))}
      <Box p={[x1 - 0.35, y + 0.65, z0 + 0.45]} s={[0.55, 1.3, 0.6]} c="#3e3328" r={0.5} />
      {[0.35, 0.75, 1.1].map((sy) => <Box key={sy} p={[x1 - 0.35, y + sy, z0 + 0.76]} s={[0.3, 0.03, 0.02]} c="#b59a62" r={0.3} />)}
      <mesh position={[x1 - 0.4, y + 0.9, z1 - 0.5]} castShadow><cylinderGeometry args={[0.02, 0.03, 1.8, 8]} /><meshStandardMaterial color={WOOD} roughness={0.5} /></mesh>
      <mesh position={[x1 - 0.4, y + 1.78, z1 - 0.5]} castShadow><sphereGeometry args={[0.13, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2]} /><meshStandardMaterial color="#1c1916" roughness={0.6} /></mesh>
    </group>
  )
}
