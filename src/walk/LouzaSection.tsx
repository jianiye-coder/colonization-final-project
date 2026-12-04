import { useEffect, useMemo } from 'react'
import { useGLTF } from '@react-three/drei'
import { useLoader } from '@react-three/fiber'
import { SRGBColorSpace, TextureLoader, type Mesh, type MeshStandardMaterial, type Object3D, type Texture } from 'three'

/** x-range the Blender section covers (World leaves its placeholders out of it). */
export const LOUZA_RANGE: [number, number] = [-32, 28]
/** Telegraph poles in the section (game coordinates), solid for the player. Must match POLES_N / POLES_S in
 *  blender/street_louza.py (north side photo-placed against the 1925 photograph in louza-v2). */
const POLES_N = [-29.5, -20.5, -11.4, -2.0, 5.4, 14.0, 22.5]
const POLES_S = [-22.5, -9.5, 4.0, 17.5, 31.0]
export const POLES: [number, number][] = [...POLES_N.map((x) => [x, -5.45] as [number, number]), ...POLES_S.map((x) => [x, 5.45] as [number, number])]

const lang = new URLSearchParams(location.search).get('signs') === 'zh' ? 'zh' : 'en' // English by default; ?signs=zh for the period Chinese

/**
 * Nanking Road outside Louza Police Station, built in Blender (blender/street_louza.py) from the
 * 30 May 1925 photographs: the stucco house, the gate and railings, the arcaded station block with its
 * tower, the compound tree, Dong Chong Cycle & Motor Co. as a corner building with its splayed wing and
 * the long eave running on into the next shops, a run of shophouses on both sides, the Western blocks
 * behind, poles, dense wires and lamps (louza-v2: photo-matched, see docs/louza-v2-notes.md).
 * The signboards show an English atlas with the same layout; ?signs=zh keeps the period Chinese baked into the model.
 */
export default function LouzaSection() {
  const gltf = useGLTF('/models/louza_section.glb')
  const scene = useMemo(() => {
    gltf.scene.traverse((o) => {
      const m = o as Mesh
      if (!m.isMesh) return
      // small or recessed parts (glass, shop interiors, goods, insulators, bulbs, lanterns) don't need to cast;
      // wires are merged into Louza_iron and do cast (their thin shadows on the road are in the photographs)
      m.castShadow = !/Signs|Fret|Lattice|glass|interior|goods|porcelain|bulb|lantern/i.test(m.name)
      m.receiveShadow = true
      const mat = m.material as MeshStandardMaterial
      if (mat.alphaTest > 0) mat.alphaToCoverage = true
    })
    return gltf.scene
  }, [gltf])
  return (
    <>
      <primitive object={scene} userData={{ part: 'louza' }} />
      {lang === 'en' && <EnglishSigns scene={scene} />}
    </>
  )
}

/** The English atlas, same layout (skipped with ?signs=zh). */
function EnglishSigns({ scene }: { scene: Object3D }) {
  const en = useLoader(TextureLoader, '/images/signs_en.png')
  useEffect(() => {
    en.flipY = false
    en.colorSpace = SRGBColorSpace
    const swapped: [MeshStandardMaterial, Texture | null][] = []
    scene.traverse((o) => {
      const m = o as Mesh
      if (m.isMesh && (m.material as MeshStandardMaterial).name === 'Signs') {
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

useGLTF.preload('/models/louza_section.glb')
