import { useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Environment, Lightformer } from '@react-three/drei'
import { BrightnessContrast, HueSaturation } from '@react-three/postprocessing'
import { BackSide, Color, Matrix4, ShaderMaterial, SphereGeometry, Vector3, type DirectionalLight, type Mesh } from 'three'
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
      <SkyDome sun={cfg.dir} />
      <fogExp2 attach="fog" args={[HAZE, 0.0105]} />
      <hemisphereLight args={['#e5e7ec', '#776654', 0.94]} />
      <directionalLight ref={sun} castShadow intensity={cfg.intensity} color={cfg.color}
        shadow-mapSize={[SHADOW.size, SHADOW.size]} shadow-bias={-0.00025} shadow-normalBias={0.03}
        shadow-camera-left={-SHADOW.half} shadow-camera-right={SHADOW.half} shadow-camera-top={SHADOW.halfY} shadow-camera-bottom={-SHADOW.halfY}
        shadow-camera-near={1} shadow-camera-far={SHADOW.dist} />
      {/* image-based light: a bright hazy sky overhead, a warm glow low in the sun's quarter, warm bounce off the
          pale road, and darker built-up horizons along the street so façades in shade keep their depth */}
      <Environment key={key} resolution={256} frames={1} environmentIntensity={0.75}>
        <Lightformer form="rect" intensity={1.3} color="#ece4d2" position={[0, 14, 0]} rotation-x={Math.PI / 2} scale={[50, 50, 1]} />
        <Lightformer form="rect" intensity={0.8} color="#cedde8" position={[-18, 8, 5]} scale={[16, 8, 1]} target={[0, 0, 0]} />
        <Lightformer form="circle" intensity={2.2} color="#f6dcae" position={glow as [number, number, number]} scale={14} target={[0, 0, 0]} />
        <Lightformer form="rect" intensity={0.5} color="#c9b391" position={[0, -2, 0]} rotation-x={-Math.PI / 2} scale={[50, 50, 1]} />
        <Lightformer form="rect" intensity={0.22} color="#8f8170" position={[0, 4, 14]} scale={[70, 8, 1]} />
        <Lightformer form="rect" intensity={0.22} color="#8f8170" position={[0, 4, -14]} rotation-y={Math.PI} scale={[70, 8, 1]} />
      </Environment>
    </>
  )
}

/**
 * The sky over the street: a dome that travels with the camera. Pale, smoky blue overhead fading to the warm
 * coal-and-river haze at the horizon (the same colour as the fog, so the far end of the road dissolves into it),
 * a glow around the sun, and a thin layer of fair-weather cloud drifting slowly east on the sea wind.
 * The photographs of the afternoon show hard sun shadows, so the cloud is broken, never overcast.
 */
const skyGeo = new SphereGeometry(500, 48, 24)
const skyMat = new ShaderMaterial({
  side: BackSide, depthWrite: false, fog: false,
  uniforms: {
    uSun: { value: new Vector3(0, 1, 0) },
    uTime: { value: 0 },
    uZenith: { value: new Color('#86a3bf') },
    uMid: { value: new Color('#bcc6c8') },
    uHorizon: { value: new Color(HAZE).lerp(new Color('#e6dcc4'), 0.45) },
    uSunCol: { value: new Color('#fff0d2') },
    uCloudLit: { value: new Color('#fcf9f3') },
    uCloudShade: { value: new Color('#97958f') },
  },
  vertexShader: /* glsl */ `
    varying vec3 vDir;
    void main() {
      vDir = position;
      vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      gl_Position = p.xyww; // on the far plane, behind everything
    }`,
  fragmentShader: /* glsl */ `
    uniform vec3 uSun, uZenith, uMid, uHorizon, uSunCol, uCloudLit, uCloudShade;
    uniform float uTime;
    varying vec3 vDir;
    float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
    float noise(vec2 p) {
      vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
    }
    float fbm(vec2 p) {
      float v = 0.0, a = 0.5;
      for (int i = 0; i < 6; i++) { v += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
      return v;
    }
    void main() {
      vec3 d = normalize(vDir);
      float h = max(d.y, 0.0);
      // sky gradient: haze band at the horizon, smoky blue overhead
      vec3 col = mix(uHorizon, uMid, smoothstep(0.0, 0.22, h));
      col = mix(col, uZenith, smoothstep(0.18, 0.9, h));
      // the sun: a broad warm bloom in the haze, a tighter glow, and the disc
      float s = max(dot(d, uSun), 0.0);
      col += uSunCol * (0.22 * pow(s, 6.0) + 0.35 * pow(s, 48.0)) + uSunCol * smoothstep(0.9993, 0.9997, s) * 1.6;
      // fair-weather cloud on a flat layer overhead, drifting
      vec2 uv = d.xz / (h + 0.09) * 2.6 + vec2(uTime * 0.012, uTime * 0.004);
      vec2 warp = vec2(fbm(uv * 0.6 + 1.7), fbm(uv * 0.6 + 8.3)) - 0.5;
      float n = fbm(uv + warp * 1.4);                                     // billowing heaps, not smears
      float horizon = smoothstep(0.03, 0.3, h);
      float body = smoothstep(0.5, 0.6, n);                                // the heaps, with soft but definite edges
      float wisp = smoothstep(0.42, 0.52, n) * 0.3;                        // thin veils round them
      float cover = max(body, wisp) * horizon;
      float thick = smoothstep(0.56, 0.8, n);                              // seen from below, thick cloud is darker
      float lit = 0.8 + 0.2 * pow(s, 3.0);
      vec3 cloud = mix(uCloudLit, uCloudShade, thick * 0.7) * lit + uSunCol * pow(s, 10.0) * 0.5 * (1.0 - thick);
      col = mix(col, cloud, cover * 0.95);
      // haze over everything near the horizon, so the far clouds sink into it
      col = mix(col, uHorizon, (1.0 - smoothstep(0.0, 0.14, h)) * 0.7);
      gl_FragColor = vec4(col, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
})

function SkyDome({ sun }: { sun: Vector3 }) {
  const ref = useRef<Mesh>(null)
  useFrame(({ camera }, dt) => {
    ref.current?.position.copy(camera.position)
    skyMat.uniforms.uSun.value.copy(sun)
    skyMat.uniforms.uTime.value += dt
  })
  return <mesh ref={ref} geometry={skyGeo} material={skyMat} frustumCulled={false} renderOrder={-1} />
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
