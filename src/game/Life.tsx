import { useEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Box3, BoxGeometry, CylinderGeometry, MeshStandardMaterial, Ray, Vector3, type Group, type Mesh } from 'three'
import Figure from './Figure'
import { merge, type V3 } from './geo'
import type { Outfit } from '../lib/content'
import { TRAM, nav } from '../lib/nav'
import { rng } from '../lib/rand'
import { useGame } from '../lib/store'

const COATS = ['#4a4038', '#36404c', '#5b4a3a', '#3d5a7a', '#6a5a48', '#2f3a33', '#5a3f3a', '#7d725e', '#d8d0bc', '#b9c0c4']
const HATS = ['cap', 'none', 'fedora', 'straw', 'none', 'bowler']

type Walker = { outfit: Outfit; z: number; x0: number; v: number; rickshaw: boolean; passenger: boolean }

function walkers(seed = 30): Walker[] {
  const r = rng(seed)
  const outfit = (): Outfit => ({ coat: r.pick(COATS), trousers: r.pick(['#2c2620', '#3b3128', '#262a30']), skin: r.pick(['#c99a6e', '#d4a77e', '#b98a5f', '#e6c3a0']), hat: r.pick(HATS), hatColor: r.pick(['#2a2420', '#1d1a18', '#3a3630']) })
  const out: Walker[] = []
  for (let i = 0; i < 12; i++) out.push({ outfit: outfit(), z: r.pick([-6.2, -7.4, 6.2, 7.4]) + r.range(-0.3, 0.3), x0: r.range(-44, 44), v: r.range(1.1, 1.7) * (i % 2 ? 1 : -1), rickshaw: false, passenger: false })
  for (let i = 0; i < 4; i++) out.push({
    outfit: { coat: '#3d5a7a', trousers: '#2f4560', skin: '#c49067', hat: 'straw', hatColor: '#c9a85c' },
    z: i % 2 ? 3.7 : -3.7, x0: r.range(-40, 40), v: (i % 2 ? -1 : 1) * r.range(2.4, 3.0), rickshaw: true, passenger: i < 2,
  })
  return out
}
const WALKERS = walkers()
/** Simulation state lives outside React so the harness can reset it deterministically. */
export const life = { xs: WALKERS.map((w) => w.x0) }
export function resetLife() { life.xs = WALKERS.map((w) => w.x0); nav.tramX = -30; tram.v = TRAM_SPEED; tram.clearFor = 0 }

/** People going about their day. In the afternoon they keep east of the crowd at Louza. */
export function Traffic() {
  return <group userData={{ part: 'walkers' }}>{WALKERS.map((w, i) => <WalkerActor key={i} w={w} i={i} />)}<Tram /></group>
}

function WalkerActor({ w, i }: { w: Walker; i: number }) {
  const g = useRef<Group>(null)
  useFrame((_, dt) => {
    const afternoon = useGame.getState().phase === 'afternoon'
    const lo = afternoon ? -14 : -50
    let x = life.xs[i] + w.v * Math.min(dt, 0.05)
    if (x > 50) x = lo
    if (x < lo) x = 50
    life.xs[i] = x
    if (g.current) g.current.position.x = x
  })
  return (
    <group ref={g} position={[w.x0, 0, w.z]} rotation-y={w.v > 0 ? Math.PI / 2 : -Math.PI / 2}>
      <Figure outfit={w.outfit} speed={() => Math.abs(w.v)} rickshaw={w.rickshaw} passenger={w.passenger} scale={0.98} />
    </group>
  )
}

// ---------- tram ----------
const TRAM_SPEED = 3.2
const tram = { v: TRAM_SPEED, clearFor: 0, bellAt: -99 }
const LOWER = merge([
  { g: new BoxGeometry(8, 1.1, 2.1), color: '#2f5a45', p: [0, 0.9, 0] },
  { g: new BoxGeometry(7.6, 0.25, 1.9), color: '#1c1a18', p: [0, 0.22, 0] },
])
const UPPER = merge([
  { g: new BoxGeometry(8, 1.1, 2.1), color: '#e3d6b4', p: [0, 2.0, 0] },
  ...Array.from({ length: 6 }, (_, i) => ({ g: new BoxGeometry(0.9, 0.62, 2.14), color: '#2b2a28', p: [-3.2 + i * 1.28, 2.05, 0] as V3 })),
  { g: new BoxGeometry(8.3, 0.18, 2.3), color: '#3b3530', p: [0, 2.68, 0] },
  { g: new CylinderGeometry(0.03, 0.03, 2.2, 5), color: '#222222', p: [0, 3.6, 0], r: [0, 0, 0.5] },
])
const upperMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.7, transparent: true })
const lowerMat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.7, transparent: true })

const box = new Box3(), ray = new Ray(), hit = new Vector3(), eye = new Vector3(), target = new Vector3()

/**
 * Two draw calls. Eases to a stop when the player is in the swept box ahead of its front
 * bumper, resumes 1 s after it clears, fades its upper body when it stands between the
 * camera and the player, and in the afternoon stays halted east of the crowd.
 */
export function Tram() {
  const g = useRef<Group>(null), up = useRef<Mesh>(null)
  const camera = useThree((s) => s.camera)
  const phase = useGame((s) => s.phase)
  useEffect(() => { if (phase === 'afternoon') { nav.tramX = -6; tram.v = 0 } }, [phase])

  useFrame(({ clock }, rawDt) => {
    const dt = Math.min(rawDt, 0.05)
    const p = nav.player
    if (useGame.getState().phase === 'afternoon') {
      nav.tramX = -6; tram.v = 0
    } else {
      const ahead = p.x - (nav.tramX + TRAM.half)
      const blocked = Math.abs(p.z - TRAM.z) < TRAM.width + 0.4 && ahead > -0.3 && ahead < 3.5
      if (blocked) tram.clearFor = 0
      else tram.clearFor += dt
      const want = blocked || tram.clearFor < 1 ? 0 : TRAM_SPEED
      // ease (≈0.6 s to stop from full speed)
      const acc = TRAM_SPEED / 0.6
      tram.v += Math.max(-acc * dt, Math.min(acc * dt, want - tram.v))
      if (blocked && tram.v < 0.5 && clock.elapsedTime - tram.bellAt > 12) {
        tram.bellAt = clock.elapsedTime
        useGame.getState().toast('Clang! The tram stops for you.')
      }
      nav.tramX += tram.v * dt
      if (nav.tramX > 60) nav.tramX = -60
    }
    if (g.current) g.current.position.x = nav.tramX

    // fade when it occludes the player (camera → chest segment hits the tram box)
    // a slightly longer box so the fade starts before the tram actually covers the player
    box.min.set(nav.tramX - TRAM.half - 1.5, 0, TRAM.z - TRAM.width)
    box.max.set(nav.tramX + TRAM.half + 1.5, 2.8, TRAM.z + TRAM.width)
    eye.copy(camera.position)
    target.set(p.x, 1.1, p.z)
    ray.set(eye, target.clone().sub(eye).normalize())
    const occludes = !!ray.intersectBox(box, hit) && hit.distanceTo(eye) < target.distanceTo(eye) && !box.containsPoint(target)
    const want = occludes ? 0.3 : 1
    upperMat.opacity += (want - upperMat.opacity) * Math.min(1, dt * 14)
    upperMat.depthWrite = upperMat.opacity > 0.95
    lowerMat.opacity = upperMat.opacity
    lowerMat.depthWrite = upperMat.depthWrite
  })
  return (
    <group ref={g} position={[nav.tramX, 0, TRAM.z]} userData={{ part: 'tram' }}>
      <mesh geometry={LOWER} material={lowerMat} castShadow receiveShadow />
      <mesh ref={up} geometry={UPPER} material={upperMat} castShadow />
    </group>
  )
}
