import { useEffect, useMemo } from 'react'
import { useGLTF } from '@react-three/drei'
import { useLoader } from '@react-three/fiber'
import { SRGBColorSpace, TextureLoader, type Mesh, type MeshStandardMaterial } from 'three'

/** x-range the Blender section covers (World leaves its placeholders out of it). */
export const LOUZA_RANGE: [number, number] = [-32, 28]
/** Telegraph poles in the section (game coordinates), solid for the player. */
export const POLES: [number, number][] = [-29, -16, -2.5, 11, 24.5].flatMap((x) => [[x, -5.45], [x + 6.5, 5.45]] as [number, number][])

const lang = new URLSearchParams(location.search).get('signs') === 'en' ? 'en' : 'zh'

/**
 * Nanking Road outside Louza Police Station, built in Blender (blender/street_louza.py) from the
 * 30 May 1925 photographs: the stucco house, the gate and railings, the arcaded station block with its
 * tower, Dong Chong Cycle & Motor Co., a run of shophouses on both sides, poles, wires and lamps.
 * ?signs=en swaps the period Chinese signboards for an English atlas with the same layout.
 */
export default function LouzaSection() {
  const gltf = useGLTF('/models/louza_section.glb')
  const en = useLoader(TextureLoader, '/images/signs_en.png')
  const scene = useMemo(() => {
    gltf.scene.traverse((o) => {
      const m = o as Mesh
      if (!m.isMesh) return
      m.castShadow = !/wire|Signs|Fret|Lattice/i.test(m.name)
      m.receiveShadow = true
      const mat = m.material as MeshStandardMaterial
      if (mat.alphaTest > 0) mat.alphaToCoverage = true
    })
    return gltf.scene
  }, [gltf])
  useEffect(() => {
    if (lang !== 'en') return
    en.flipY = false
    en.colorSpace = SRGBColorSpace
    scene.traverse((o) => {
      const m = o as Mesh
      if (m.isMesh && (m.material as MeshStandardMaterial).name === 'Signs') {
        const mat = m.material as MeshStandardMaterial
        mat.map = en
        mat.needsUpdate = true
      }
    })
  }, [en, scene])
  return <primitive object={scene} userData={{ part: 'louza' }} />
}

useGLTF.preload('/models/louza_section.glb')
