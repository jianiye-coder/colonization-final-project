import { useEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Raycaster, Vector2, type Mesh, type MeshStandardMaterial } from 'three'
import atlas from '../../assets-src/street/signs.json'
import { fp } from './scene'

/** What the period signboards in the Louza section say (signs.json ids; blender/street_textures.py SIGNS). */
export const SIGN_TEXT: Record<string, { zh: string; en: string; note?: string }> = {
  tongchang: { zh: '同昌車行', en: 'Dong Chong Cycle Shop', note: 'The firm’s own English name, on the raised letters above, is Dong Chong Cycle & Motor Co.' },
  dc_vert: { zh: '同昌車行', en: 'Dong Chong Cycle Shop' },
  dc_vert2: { zh: '腳踏車', en: 'Bicycles', note: 'Literally “foot-pedal carts”.' },
  round: { zh: '車', en: 'Cycles', note: 'The character means any wheeled vehicle, from a cart to a rickshaw.' },
  silk: { zh: '綢緞洋貨', en: 'Silks, satins and foreign goods' },
  pharm: { zh: '中西大藥房', en: 'Chinese and Western Pharmacy' },
  tea: { zh: '茶葉老店', en: 'Old-established tea shop' },
  hats: { zh: '鞋帽莊', en: 'Shoes and hats' },
  clock: { zh: '鐘錶眼鏡', en: 'Clocks, watches and spectacles' },
  sale1: { zh: '大減價', en: 'Great sale' },
  sale2: { zh: '新到洋貨', en: 'Foreign goods, just arrived' },
  sale3: { zh: '童叟無欺', en: 'Honest prices for young and old', note: 'Literally “cheats neither child nor old man”.' },
  louza: { zh: '工部局老閘捕房', en: 'Municipal Council · Louza Police Station', note: '工部局, the “Works Department”, was the Chinese name for the foreign-elected Shanghai Municipal Council.' },
  fascia1: { zh: '協記綢莊', en: 'Hsieh Kee silk house' },
  fascia2: { zh: '源豐南貨', en: 'Yuen Fung, southern provisions', note: '南貨: dried and preserved foods from the south.' },
  notice: { zh: '工部局警務處告示', en: 'Notices of the Shanghai Municipal Police' },
}

const RECTS = Object.entries((atlas as { signs: Record<string, { uv: number[] }> }).signs)
  .filter(([id]) => id in SIGN_TEXT)
  .map(([id, s]) => ({ id, u0: s.uv[0], v0: s.uv[1], u1: s.uv[2], v1: s.uv[3] }))

/** Blender's v runs up from the bottom; glTF (and three with flipY off) runs down from the top. */
function signAt(u: number, v: number) {
  const vb = 1 - v
  return RECTS.find((r) => u >= r.u0 && u <= r.u1 && vb >= r.v0 && vb <= r.v1)?.id ?? null
}

const ray = new Raycaster(), centre = new Vector2(0, 0)
ray.far = 20 // across the road at most; keeps far signs behind the tram or a corner from answering

/**
 * Reading the street: the signboards stay in period Chinese; aim the reticle at one and click to read it.
 * onLook fires when the sign under the reticle changes; onRead when it is clicked.
 */
export default function SignReader({ onLook, onRead, paused }: { onLook: (id: string | null) => void; onRead: (id: string) => void; paused: boolean }) {
  const { camera, scene, gl } = useThree()
  const meshes = useRef<Mesh[]>([])
  const looking = useRef<string | null>(null)
  const acc = useRef(0)

  useFrame((_, dt) => {
    acc.current += dt
    if (acc.current < 0.12) return
    acc.current = 0
    if (!meshes.current.length || !meshes.current[0].parent) { // first load, or the section remounted
      meshes.current = []
      scene.traverse((o) => {
        const m = o as Mesh
        if (m.isMesh && (m.material as MeshStandardMaterial)?.name === 'Signs') meshes.current.push(m)
      })
      if (!meshes.current.length) return
    }
    let id: string | null = null
    if (!paused) {
      ray.setFromCamera(centre, camera)
      const hit = ray.intersectObjects(meshes.current, false)[0]
      if (hit?.uv) id = signAt(hit.uv.x, hit.uv.y)
    }
    if (id !== looking.current) { looking.current = id; onLook(id) }
  })

  useEffect(() => {
    const el = gl.domElement
    const down = (e: MouseEvent) => { if (e.button === 0 && fp.locked && looking.current) onRead(looking.current) }
    el.addEventListener('mousedown', down)
    return () => el.removeEventListener('mousedown', down)
  }, [gl, onRead])
  return null
}
