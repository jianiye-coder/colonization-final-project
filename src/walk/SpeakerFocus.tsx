import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Object3D, SpotLight, Vector3 } from 'three'
import { chen, fp } from './scene'
import { CHECKPOINT, story } from './day'
import { ROWE_GATE, WU } from './lyle'

/**
 * Who is speaking to you, made visible without a bigger caption box:
 *  - a soft fill light on the face of the nearest key character (Chen Liang, Mr. Wu, the constable at the
 *    checkpoint, Sergeant Rowe at the gate) once you are within a few metres, from your side of them;
 *  - (off, SPEAKING_FX) while that person is speaking, a rim light from behind and a vignette centred on their face.
 * WalkPage sets `speaker.who` to the speaker of the line on screen ('' when none); Chen's timed lines set
 * chen.talking, which counts too.
 */
export const speaker = { who: '' }
/** Where Mr. Chen is (Story moves him; far away when he is not in the street). */
export const mrChenAt = new Vector3(999, 0, 999)

type Key = { name: string[]; at: Vector3; face: number }
const NEAR = 8 // m: the fill starts to come up inside this
const SPEAKING_FX = false // the rim light and vignette while someone speaks: off (Jenny: "人说话的时候 不用高亮")
const tmp = { a: new Vector3(), b: new Vector3(), c: new Vector3(), s: new Vector3() }
const AT = { chen: new Vector3(), wu: new Vector3(), rowe: new Vector3(), cop: new Vector3(), mrchen: new Vector3() } // each key character's own (tmp is for the frame's sums)

function keyCharacters(out: Key[]) {
  out.length = 0
  if (chen.state !== 'gone') out.push({ name: ['Chen Liang'], at: AT.chen.set(chen.pos.x, chen.pos.y, chen.pos.z), face: chen.state === 'ride' || chen.state === 'down' ? 1.05 : 1.55 })
  if (story.as === 'lyle' && story.stage === 'stroll') out.push({ name: ['Mr. Wu'], at: AT.wu.set(WU.x, 0.12, WU.z), face: 1.55 })
  if (story.as === 'lyle' && (story.stage === 'stroll' || story.stage === 'afternoon')) out.push({ name: ['Mr. Chen'], at: AT.mrchen.copy(mrChenAt), face: 1.55 })
  if (story.as === 'lyle' && (story.stage === 'afternoon' || story.stage === 'gate')) out.push({ name: ['Sergeant Rowe'], at: AT.rowe.set(ROWE_GATE.x, 0.12, ROWE_GATE.z), face: 1.62 })
  if (story.as === 'zhou' && (story.stage === 'pull' || story.stage === 'checkpoint')) out.push({ name: ['The constable', 'Constable'], at: AT.cop.set(CHECKPOINT.x, 0, CHECKPOINT.z), face: 1.65 })
  return out
}

export default function SpeakerFocus() {
  const { camera, scene, gl } = useThree()
  const fill = useRef<SpotLight>(null)
  const rim = useRef<SpotLight>(null)
  const targets = useMemo(() => ({ fill: new Object3D(), rim: new Object3D() }), [])
  const state = useRef({ fill: 0, talk: 0, keys: [] as Key[] })
  // the vignette: a DOM layer over the canvas, its centre on the speaker's face
  const vignette = useMemo(() => {
    const d = document.createElement('div')
    d.setAttribute('aria-hidden', 'true')
    Object.assign(d.style, { position: 'absolute', inset: '0', pointerEvents: 'none', opacity: '0', transition: 'none', zIndex: '1' })
    return d
  }, [])
  useEffect(() => {
    scene.add(targets.fill, targets.rim)
    const host = gl.domElement.parentElement
    host?.appendChild(vignette)
    return () => { scene.remove(targets.fill, targets.rim); vignette.remove() }
  }, [scene, gl, targets, vignette])

  useFrame((_, rawDt) => {
    const dt = Math.min(rawDt, 0.05)
    const st = state.current
    const keys = keyCharacters(st.keys)
    // the nearest key character in front of you (the speaker, if it is one of them)
    let best: Key | null = null, bestD = Infinity
    for (const k of keys) {
      const d = Math.hypot(k.at.x - fp.pos.x, k.at.z - fp.pos.z)
      const speaking = k.name.includes(speaker.who) || (k.name[0] === 'Chen Liang' && chen.talking)
      const score = speaking ? d - 100 : d
      if (score < bestD) { bestD = score; best = k }
    }
    const d = best ? Math.hypot(best.at.x - fp.pos.x, best.at.z - fp.pos.z) : Infinity
    const speaking = !!best && (best.name.includes(speaker.who) || (best.name[0] === 'Chen Liang' && chen.talking))
    st.fill += ((d < NEAR ? 1 - Math.max(0, d - 2.5) / (NEAR - 2.5) : 0) - st.fill) * Math.min(1, dt * 3)
    st.talk += ((speaking && d < 12 ? 1 : 0) - st.talk) * Math.min(1, dt * 4)
    const f = fill.current, r = rim.current
    if (best && f && r) {
      const face = tmp.a.set(best.at.x, best.at.y + best.face, best.at.z)
      const toCam = tmp.b.set(camera.position.x - face.x, 0, camera.position.z - face.z).normalize()
      const side = tmp.c.set(-toCam.z, 0, toCam.x) // to your left of them
      // fill: from your side, a little to the left and above, 1.6 m out
      f.position.set(face.x + toCam.x * 1.6 + side.x * 0.5, face.y + 0.35, face.z + toCam.z * 1.6 + side.z * 0.5)
      targets.fill.position.copy(face)
      f.intensity = 4 * st.fill // enough to find the face; more washes a black tunic grey. Not brighter while they speak (Jenny: no highlight on the speaker)
      // rim: from behind them, above, only while they speak
      r.position.set(face.x - toCam.x * 1.4 - side.x * 0.4, face.y + 0.6, face.z - toCam.z * 1.4 - side.z * 0.4)
      targets.rim.position.set(face.x, face.y - 0.25, face.z)
      r.intensity = SPEAKING_FX ? 10 * st.talk : 0
      // the vignette round their face, on screen
      const p = tmp.s.copy(face).project(camera)
      if (SPEAKING_FX && p.z < 1 && st.talk > 0.01) {
        const x = (p.x * 0.5 + 0.5) * 100, y = (-p.y * 0.5 + 0.5) * 100
        vignette.style.background = `radial-gradient(ellipse 55% 65% at ${x.toFixed(1)}% ${y.toFixed(1)}%, rgba(10,8,6,0) 35%, rgba(10,8,6,0.55) 100%)`
        vignette.style.opacity = (0.85 * st.talk).toFixed(3)
      } else vignette.style.opacity = '0'
    } else {
      if (f) f.intensity = 0
      if (r) r.intensity = 0
      vignette.style.opacity = '0'
    }
  })

  return (
    <>
      <spotLight ref={fill} target={targets.fill} angle={0.55} penumbra={0.9} distance={6} decay={1.6} color="#ffe9cf" intensity={0} />
      <spotLight ref={rim} target={targets.rim} angle={0.6} penumbra={0.8} distance={5} decay={1.6} color="#fff3dc" intensity={0} />
    </>
  )
}
