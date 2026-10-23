import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useLoader } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { SRGBColorSpace, TextureLoader, type Group, type Mesh, type MeshStandardMaterial, type Object3D, type Texture } from 'three'
import { TRAM, nav } from '../lib/nav'
import { useGame } from '../lib/store'

const TRAM_SPEED = 3.2
const tram = { v: TRAM_SPEED, clearFor: 0, bellAt: -99 }
const lang = new URLSearchParams(location.search).get('signs') === 'en' ? 'en' : 'zh'

/** Start state, as resetLife does for the diorama's tram (nav.tramX is shared between the two routes). */
export function resetTram() { nav.tramX = -30; tram.v = TRAM_SPEED; tram.clearFor = 0; tram.bellAt = -99 }

/**
 * The walk's tram (#/walk): a Brush-built four-wheel single-deck motor car of the Shanghai Electric
 * Construction Co., c.1925, built in Blender (blender/tram.py: saloon, end platforms, clerestory roof,
 * trolley pole up to the contact wire, roof boards). Same movement and stop logic as `Tram` in
 * src/game/Life.tsx: it runs east along the south track, eases to a stop when the player is in the box
 * ahead of its front dash, rings once (toast), and moves off 1 s after the way is clear; in the afternoon
 * it stands east of the crowd. No occlusion fade: in first person the camera is the player.
 * Its state resets on mount. ?signs=en swaps the boards for English ones. (The stop toast goes to the
 * store; /walk has no toast display yet.)
 */
export default function TramCar() {
  const g = useRef<Group>(null)
  const gltf = useGLTF('/models/tram.glb')
  const phase = useGame((s) => s.phase)
  // fresh state on every visit: a new Canvas restarts its clock, and /diorama may have left nav.tramX elsewhere
  useEffect(() => { if (useGame.getState().phase !== 'afternoon') resetTram() }, [])
  const scene = useMemo(() => {
    gltf.scene.traverse((o) => {
      const m = o as Mesh
      if (!m.isMesh) return
      m.castShadow = true
      m.receiveShadow = true
    })
    return gltf.scene
  }, [gltf])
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
  })
  return (
    <group ref={g} position={[nav.tramX, 0, TRAM.z]} userData={{ part: 'tram' }}>
      <primitive object={scene} />
      {lang === 'en' && <EnglishBoards scene={scene} />}
    </group>
  )
}

/** ?signs=en: English roof and route boards (loaded only when asked for). */
function EnglishBoards({ scene }: { scene: Object3D }) {
  const en = useLoader(TextureLoader, '/images/tram_boards_en.png')
  useEffect(() => {
    en.flipY = false
    en.colorSpace = SRGBColorSpace
    const swapped: [MeshStandardMaterial, Texture | null][] = []
    scene.traverse((o) => {
      const m = o as Mesh
      if (m.isMesh && (m.material as MeshStandardMaterial).name === 'TramBoards') {
        const mat = m.material as MeshStandardMaterial
        swapped.push([mat, mat.map])
        mat.map = en
        mat.needsUpdate = true
      }
    })
    return () => { for (const [mat, map] of swapped) { mat.map = map; mat.needsUpdate = true } }
  }, [en, scene])
  return null
}

useGLTF.preload('/models/tram.glb')
