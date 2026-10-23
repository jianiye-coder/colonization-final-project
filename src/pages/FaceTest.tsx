import { Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Environment, Lightformer, OrbitControls, useGLTF } from '@react-three/drei'
import { EffectComposer, N8AO, ToneMapping, Vignette } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'
import { Bone, Color, Material, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Quaternion, SkinnedMesh, Vector3, type Object3D } from 'three'

/**
 * Design v2 · review M1 — the face gate (#/face).
 * Chen Liang's head and bust in a plain street box, under the game's lighting and post chain.
 *   ?shade=a  exported PBR as-is
 *   ?shade=b  physical skin: sheen + softer roughness, clearcoat eyes
 *   ?shade=c  b + wrap lighting (light bleeding past the terminator, a cheap stand-in for subsurface)
 * Eyes track the camera (eye_L / eye_R bones, ±25°), blinks every 2–6 s, a slow breath in the head.
 */

const VIEWS = {
  front: { pos: [0, 1.6, 1.2], target: [0, 1.58, 0], label: '1.2 m front' },
  three: { pos: [0.78, 1.6, 0.92], target: [0, 1.58, 0], label: '1.2 m ¾' },
  far: { pos: [0.8, 1.6, 3.9], target: [0, 1.4, 0], label: '4 m' },
} as const
type ViewId = keyof typeof VIEWS

const params = new URLSearchParams(location.search)

export default function FaceTest() {
  const [shade, setShade] = useState(params.get('shade') ?? 'c')
  const [view, setView] = useState<ViewId>((params.get('view') as ViewId) ?? 'front')
  const [sweep, setSweep] = useState(params.get('sweep') === '1')
  return (
    <div className="facetest">
      <Canvas shadows="percentage" dpr={[1, 2]} camera={{ fov: 30, near: 0.05, far: 50, position: [0, 1.6, 1.2] }}>
        <color attach="background" args={['#cfc6b3']} />
        <Suspense fallback={null}>
          <Street />
          <Chen shade={shade} />
          <Lights />
          <Rig view={view} sweep={sweep} />
        </Suspense>
        {params.get('debug') !== 'nofx' && (
          <EffectComposer multisampling={4} enableNormalPass={false}>
            <N8AO halfRes aoRadius={0.35} distanceFalloff={0.6} intensity={2.2} color="#2b1c12" quality="high" />
            <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
            <Vignette offset={0.32} darkness={0.3} />
          </EffectComposer>
        )}
      </Canvas>
      <div className="facetest__ui">
        <p className="eyebrow">Face gate · Chen Liang (composite)</p>
        <div>{(Object.keys(VIEWS) as ViewId[]).map((v) => <button key={v} className={v === view ? 'is-on' : ''} onClick={() => { setSweep(false); setView(v) }}>{VIEWS[v].label}</button>)}
          <button className={sweep ? 'is-on' : ''} onClick={() => setSweep(!sweep)}>Gaze sweep</button></div>
        <div>{['a', 'b', 'c'].map((s) => <button key={s} className={s === shade ? 'is-on' : ''} onClick={() => setShade(s)}>Shading {s.toUpperCase()}</button>)}</div>
      </div>
    </div>
  )
}

function Street() {
  // a plain stucco street box: ground, a façade behind, a side wall — enough to judge a face in context
  return (
    <group>
      <mesh rotation-x={-Math.PI / 2} receiveShadow><planeGeometry args={[30, 30]} /><meshStandardMaterial color="#8a8070" roughness={0.95} /></mesh>
      <mesh position={[0, 4, -3.5]} receiveShadow><boxGeometry args={[20, 8, 0.3]} /><meshStandardMaterial color="#c9c0ad" roughness={0.9} /></mesh>
      <mesh position={[-4.5, 4, 0]} receiveShadow><boxGeometry args={[0.3, 8, 12]} /><meshStandardMaterial color="#b9ab90" roughness={0.9} /></mesh>
    </group>
  )
}

function Lights() {
  // overcast late-May afternoon: big soft sky, a weak warm sun, bounce from the street
  return (
    <>
      <Environment resolution={256} frames={1}>
        <Lightformer form="rect" intensity={1.6} color="#f2ece0" position={[0, 6, 2]} rotation-x={Math.PI / 2} scale={[12, 12, 1]} />
        <Lightformer form="rect" intensity={0.7} color="#d9cdb6" position={[4, 2, 3]} rotation-y={-Math.PI / 3} scale={[6, 4, 1]} />
        <Lightformer form="rect" intensity={0.45} color="#a8957a" position={[0, -1, 2]} rotation-x={-Math.PI / 2} scale={[10, 10, 1]} />
      </Environment>
      <hemisphereLight args={['#efe6d4', '#6b5c48', 0.55]} />
      <directionalLight castShadow position={[2.5, 4.5, 3]} intensity={1.2} color="#ffe9cc" shadow-mapSize={[2048, 2048]} shadow-bias={-0.0002} shadow-normalBias={0.015} shadow-radius={6}
        shadow-camera-left={-1.5} shadow-camera-right={1.5} shadow-camera-top={2.2} shadow-camera-bottom={-0.2} />
    </>
  )
}

function Rig({ view, sweep }: { view: ViewId; sweep: boolean }) {
  const { camera } = useThree()
  const ctl = useRef<{ target: Vector3; update: () => void } | null>(null)
  useEffect(() => {
    const v = VIEWS[view]
    camera.position.set(...(v.pos as unknown as [number, number, number]))
    ctl.current?.target.set(...(v.target as unknown as [number, number, number]))
    ctl.current?.update()
  }, [view, camera])
  useFrame(({ clock }) => {
    if (!sweep) return
    // the camera walks a slow arc in front of him; the eyes should follow it
    const t = clock.elapsedTime * 0.35
    camera.position.set(Math.sin(t) * 0.9, 1.6 + Math.sin(t * 0.7) * 0.12, 1.05 + Math.cos(t) * 0.15)
    camera.lookAt(0, 1.58, 0)
  })
  return <OrbitControls ref={ctl as never} enabled={!sweep} target={[0, 1.58, 0]} minDistance={0.4} maxDistance={8} />
}

const EYE_LIMIT = (25 * Math.PI) / 180

function Chen({ shade }: { shade: string }) {
  const gltf = useGLTF(params.get('cap') === '0' ? '/models/chen_nocap.glb' : '/models/chen.glb')
  const { camera } = useThree()
  const scene = gltf.scene
  const parts = useMemo(() => {
    const morphs: Mesh[] = []
    const eyes: { bone: Bone; rest: Quaternion; fwd: Vector3 }[] = []
    let head: Bone | null = null
    const skins: Record<string, Material> = {}
    scene.traverse((o: Object3D) => {
      const m = o as Mesh
      if (m.isMesh) {
        m.castShadow = true
        m.receiveShadow = true
        m.frustumCulled = false
        if (m.morphTargetDictionary && 'blink_L' in m.morphTargetDictionary) morphs.push(m)
        const mat = m.material as MeshStandardMaterial
        if (mat.alphaTest > 0) mat.alphaToCoverage = true
        if (mat.name === 'Skin') skins.base = mat
      }
      const b = o as Bone
      if (b.isBone && (b.name === 'eye_L' || b.name === 'eye_R')) {
        // the bone's own +Y runs along it (forward, out of the eye)
        eyes.push({ bone: b, rest: b.quaternion.clone(), fwd: new Vector3(0, 1, 0).applyQuaternion(b.quaternion).normalize() })
      }
      if (b.isBone && b.name === 'head') head = b
    })
    return { morphs, eyes, head: head as Bone | null, skinBase: skins.base as MeshStandardMaterial | undefined }
  }, [scene])

  // shading variants for the skin
  useEffect(() => {
    const base = parts.skinBase
    if (!base) return
    let mat: Material = base
    if (shade !== 'a') {
      const phys = new MeshPhysicalMaterial({ map: base.map, roughness: 0.48, sheen: 0.35, sheenRoughness: 0.6, sheenColor: new Color('#ffd9c4'), name: 'Skin' })
      if (shade === 'c') {
        phys.onBeforeCompile = (sh) => {
          // wrap lighting: let light reach ~25% past the terminator, tinted warm (blood under the skin)
          sh.fragmentShader = sh.fragmentShader.replace('vec3 totalDiffuse = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;',
            'vec3 totalDiffuse = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;\n totalDiffuse += diffuseColor.rgb * vec3(0.06, 0.022, 0.014) * (1.0 - clamp(dot(normal, normalize(vec3(0.3, 0.8, 0.5))), 0.0, 1.0));')
        }
      }
      mat = phys
    }
    scene.traverse((o) => { const m = o as SkinnedMesh; if (m.isMesh && (m.material as Material).name === 'Skin') m.material = mat })
  }, [shade, parts, scene])

  const blink = useRef({ next: 2, t: -1 })
  const tmp = useMemo(() => ({ v: new Vector3(), p: new Vector3(), q: new Quaternion(), q2: new Quaternion(), d: new Vector3() }), [])

  useFrame(({ clock }, dt) => {
    const t = clock.elapsedTime
    // blink: 60 ms close, 90 ms open, every 2–6 s
    const b = blink.current
    if (b.t < 0 && t > b.next) b.t = 0
    let w = 0
    if (b.t >= 0) {
      b.t += dt
      w = b.t < 0.06 ? b.t / 0.06 : Math.max(0, 1 - (b.t - 0.06) / 0.09)
      if (b.t > 0.15) { b.t = -1; b.next = t + 2 + Math.random() * 4 }
    }
    for (const m of parts.morphs) {
      const d = m.morphTargetDictionary!, inf = m.morphTargetInfluences!
      inf[d.blink_L] = w; inf[d.blink_R] = w
    }
    // breath in the head (very small)
    if (parts.head) parts.head.rotation.x += Math.sin(t * 1.1) * 0.00025
    // gaze: aim each eye at the camera, clamped
    for (const e of parts.eyes) {
      const parent = e.bone.parent!
      e.bone.getWorldPosition(tmp.p)
      tmp.d.copy(camera.position).sub(tmp.p).normalize()
      // direction into the parent's space
      parent.getWorldQuaternion(tmp.q).invert()
      tmp.d.applyQuaternion(tmp.q)
      const angle = e.fwd.angleTo(tmp.d)
      if (angle > EYE_LIMIT) tmp.d.lerp(e.fwd, 1 - EYE_LIMIT / angle).normalize()
      tmp.q2.setFromUnitVectors(e.fwd, tmp.d)
      e.bone.quaternion.copy(tmp.q2).multiply(e.rest)
    }
  })

  return <primitive object={scene} />
}

