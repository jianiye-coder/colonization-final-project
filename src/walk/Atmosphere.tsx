import { useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Environment, Lightformer } from '@react-three/drei'
import { BrightnessContrast, HueSaturation } from '@react-three/postprocessing'
import { Matrix4, Vector3, type DirectionalLight } from 'three'
import { useGame } from '../lib/store'

/** A hazy late-May Shanghai day (30 May 1925): coal smoke and river damp soften the distance. */
export const SKY = '#d8ccb2'
const HAZE = '#cbbfa6'
// morning: sun from the south-east, ~50° up, raking along the south-facing north frontage so the deep eaves,
// cornices and gate piers throw long hard shadows. afternoon (the shooting was at ~15:40, and both photographs
// were taken soon after): sun low in the west-south-west, full on Dong Chong's splayed wing, as in the photos.
const SUNS = {
  morning: { dir: new Vector3(14, 24, 12).normalize(), color: '#ffe2b6', intensity: 2.9 },
  afternoon: { dir: new Vector3(-18, 15, 6.5).normalize(), color: '#ffd6a0', intensity: 2.8 },
  // dev-only photo-match light (louza-v3): an empirical fit to what the two photographs show (the deep eave shadow
  // across the top of Dong Chong's upper storey, the wing lit with no tree shadow), NOT a time of day: this
  // direction (~215°, ~58° up) is not on the sun's path over Shanghai on 30 May (215° comes ~12:20 at ~78°; 58°
  // comes ~14:05 at ~261°). The story's afternoon keeps its ~15:40 sun.
  photo: { dir: new Vector3(-6, 17, 8.7).normalize(), color: '#fff0dc', intensity: 3.0 },
}
const SUN_PARAM = new URLSearchParams(location.search).get('sun') // dev/photo-match override: ?sun=morning|afternoon|photo
const SHADOW = { half: 26, halfY: 20, size: 4096, dist: 80 }

const c = new Vector3(), fwd = new Vector3(), up = new Vector3(0, 1, 0), zero = new Vector3()

/**
 * The street's light (#/walk, design v2): a warm sun with a tight, texel-snapped shadow frustum that follows
 * the camera, a hazy sky and street bounce as image-based light, modest flat fill (walls in shade stay a dark
 * mid-grey, as in the 1925 photographs, not black), and exponential haze. The sun follows the game phase
 * (morning / afternoon). Replaces `<Lights>` + the `<Environment>`/`<fog>`/`<color>` block in WalkPage.
 * Pair with <AtmosphereGrade/> in the EffectComposer.
 */
export default function Atmosphere() {
  const sun = useRef<DirectionalLight>(null)
  const camera = useThree((s) => s.camera)
  const phase = useGame((s) => s.phase)
  const key = SUN_PARAM === 'morning' || SUN_PARAM === 'afternoon' || (SUN_PARAM === 'photo' && import.meta.env.DEV) ? SUN_PARAM : phase === 'morning' ? 'morning' : 'afternoon'
  const cfg = SUNS[key]
  // light-space basis for texel snapping; constant per sun direction
  const [lightView, inv] = useMemo(() => {
    const m = new Matrix4().lookAt(zero, cfg.dir.clone().negate(), up)
    return [m, m.clone().invert()]
  }, [cfg])
  useFrame(() => {
    const l = sun.current
    if (!l) return
    // centre the frustum ~12 m ahead of the camera (where the eye is looking), snapped to whole texels
    camera.getWorldDirection(fwd)
    fwd.y = 0
    if (fwd.lengthSq() < 1e-6) fwd.set(0, 0, -1)
    fwd.normalize()
    c.copy(camera.position).addScaledVector(fwd, 12)
    c.y = 0
    c.applyMatrix4(inv)
    const tx = (SHADOW.half * 2) / SHADOW.size, ty = (SHADOW.halfY * 2) / SHADOW.size
    c.x = Math.round(c.x / tx) * tx
    c.y = Math.round(c.y / ty) * ty
    c.applyMatrix4(lightView)
    l.position.copy(c).addScaledVector(cfg.dir, SHADOW.dist / 2)
    l.target.position.copy(c)
    l.target.updateMatrixWorld()
  })
  const glow = cfg.dir.clone().multiplyScalar(38).toArray()
  return (
    <>
      <color attach="background" args={[SKY]} />
      <fogExp2 attach="fog" args={[HAZE, 0.0105]} />
      <hemisphereLight args={['#e9e2cf', '#5a4c3d', 0.85]} />
      <directionalLight ref={sun} castShadow intensity={cfg.intensity} color={cfg.color}
        shadow-mapSize={[SHADOW.size, SHADOW.size]} shadow-bias={-0.00025} shadow-normalBias={0.03}
        shadow-camera-left={-SHADOW.half} shadow-camera-right={SHADOW.half} shadow-camera-top={SHADOW.halfY} shadow-camera-bottom={-SHADOW.halfY}
        shadow-camera-near={1} shadow-camera-far={SHADOW.dist} />
      {/* image-based light: a bright hazy sky overhead, a warm glow low in the sun's quarter, warm bounce off the
          pale road, and darker built-up horizons along the street so façades in shade keep their depth */}
      <Environment key={key} resolution={256} frames={1} environmentIntensity={0.75}>
        <Lightformer form="rect" intensity={1.3} color="#ece4d2" position={[0, 14, 0]} rotation-x={Math.PI / 2} scale={[50, 50, 1]} />
        <Lightformer form="circle" intensity={2.2} color="#f6dcae" position={glow as [number, number, number]} scale={14} target={[0, 0, 0]} />
        <Lightformer form="rect" intensity={0.5} color="#c9b391" position={[0, -2, 0]} rotation-x={-Math.PI / 2} scale={[50, 50, 1]} />
        <Lightformer form="rect" intensity={0.22} color="#8f8170" position={[0, 4, 14]} scale={[70, 8, 1]} />
        <Lightformer form="rect" intensity={0.22} color="#8f8170" position={[0, 4, -14]} rotation-y={Math.PI} scale={[70, 8, 1]} />
      </Environment>
    </>
  )
}

/**
 * Colour grade for the walk: a little desaturated and warm, with firmer contrast — the look of a period
 * print rather than a clean render. Goes inside WalkPage's <EffectComposer>, after <ToneMapping>.
 */
export function AtmosphereGrade() {
  return (
    <>
      <HueSaturation hue={0.02} saturation={-0.22} />
      <BrightnessContrast brightness={-0.02} contrast={0.14} />
    </>
  )
}
