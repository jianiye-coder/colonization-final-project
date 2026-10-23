import { Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { Canvas, useThree } from '@react-three/fiber'
import { Environment, Lightformer } from '@react-three/drei'
import { EffectComposer, N8AO, ToneMapping, Vignette } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'
import World from '../game/World'
import { Tram } from '../game/Life'
import { Lights } from '../game/Game'
import FirstPerson from './FirstPerson'
import ChenActor from './ChenActor'
import Population from './Population'
import LouzaSection, { LOUZA_RANGE } from './LouzaSection'
import Intro from './Intro'
import { SCRIPT, TALK_DIST, chen, fp, resetScene, type Beat } from './scene'
import { nav } from '../lib/nav'
import { useGame } from '../lib/store'
import Tag from '../ui/Tag'

const params = new URLSearchParams(location.search)

/**
 * Design v2, Phase 1 slice (#/walk): Nanking Road in first person as Zhou Desheng, the rickshaw puller,
 * on the morning of 30 May 1925. Walk up to Chen Liang; he notices you, turns, and hires you.
 */
export default function WalkPage() {
  const [beatId, setBeatId] = useState<string | null>(null)
  const [line, setLine] = useState(0)
  const [near, setNear] = useState(false)
  const [locked, setLocked] = useState(false)
  const [done, setDone] = useState(false)
  const [intro, setIntro] = useState(params.get('intro') !== '0')
  const beat: Beat | null = beatId ? SCRIPT[beatId] : null
  const inDialogue = !!beat

  useEffect(() => { useGame.getState().setPhase('morning'); resetScene(); nav.keys.clear() }, [])
  const shownAt = useRef(0) // each line stays at least 250 ms (review B6)

  // proximity + facing check for the prompt (4 Hz is plenty)
  useEffect(() => {
    const id = setInterval(() => {
      const dx = chen.pos.x - fp.pos.x, dz = chen.pos.z - fp.pos.z
      const d = Math.hypot(dx, dz)
      const ang = Math.atan2(-dx, -dz) - fp.yaw
      const facing = Math.abs(Math.atan2(Math.sin(ang), Math.cos(ang))) < 0.6
      setNear(d < TALK_DIST && facing)
      setLocked(fp.locked)
    }, 250)
    return () => clearInterval(id)
  }, [])

  const cur = beat?.lines[line]
  useEffect(() => { chen.talking = !!cur?.talk; shownAt.current = performance.now() }, [cur])

  const start = useCallback(() => { chen.state = 'talk'; setBeatId('hire'); setLine(0) }, [])
  const advance = useCallback(() => {
    if (!beat) return
    if (line < beat.lines.length - 1) { setLine(line + 1); return }
    if (beat.choices) return
    // end of the scene
    setBeatId(null); setLine(0); chen.talking = false; chen.state = 'attend'; setDone(true)
  }, [beat, line])
  const choose = useCallback((next: string) => { setBeatId(next); setLine(0) }, [])

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.repeat || intro) return
      if (e.code === 'KeyE' || e.code === 'Space' || e.code === 'Enter') {
        if (inDialogue && performance.now() - shownAt.current < 250) { e.preventDefault(); return }
        if (!inDialogue && near && !done) start()
        else if (inDialogue) advance()
        e.preventDefault()
      }
      const atChoices = beat && line === beat.lines.length - 1 && beat.choices
      if (atChoices) {
        const c = beat!.choices!.find((x) => x.key === e.key)
        if (c) choose(c.next)
      }
    }
    window.addEventListener('keydown', down)
    return () => window.removeEventListener('keydown', down)
  }, [inDialogue, near, done, start, advance, choose, beat, line, intro])

  const showChoices = beat && line === beat.lines.length - 1 && beat.choices

  return (
    <div className="walk">
      <Canvas shadows="percentage" dpr={[1, 1.75]} camera={{ fov: 58, near: 0.05, far: 600, position: [fp.pos.x, fp.eye, fp.pos.z] }}>
        <color attach="background" args={['#e6dcc6']} />
        <fog attach="fog" args={['#e6dcc6', 45, 140]} />
        <Lights phase="morning" />
        {/* image-based light: an overcast sky and the warm bounce off stucco and street, so faces in shade still read */}
        <Environment resolution={256} frames={1} environmentIntensity={0.6}>
          <Lightformer form="rect" intensity={1.5} color="#f1ead9" position={[0, 12, 0]} rotation-x={Math.PI / 2} scale={[40, 40, 1]} />
          <Lightformer form="rect" intensity={0.55} color="#d8c7a6" position={[0, 3, 12]} scale={[60, 8, 1]} />
          <Lightformer form="rect" intensity={0.55} color="#d8c7a6" position={[0, 3, -12]} rotation-y={Math.PI} scale={[60, 8, 1]} />
          <Lightformer form="rect" intensity={0.35} color="#a8957a" position={[0, -2, 0]} rotation-x={-Math.PI / 2} scale={[40, 40, 1]} />
        </Environment>
        <Suspense fallback={null}>
          <World variant="street" exclude={LOUZA_RANGE} />
          <LouzaSection />
          <Tram />
          <ChenActor />
        </Suspense>
        {/* the crowd streams in after the street (its own Suspense so the street never waits for it) */}
        {params.get('people') !== '0' && <Suspense fallback={null}><Population /></Suspense>}
        <FirstPerson paused={inDialogue || intro} />
        {params.get('debug') !== 'nofx' && (
          <EffectComposer multisampling={4} enableNormalPass={false}>
            <N8AO halfRes aoRadius={0.9} distanceFalloff={0.8} intensity={2.0} color="#2b1c12" quality="medium" />
            <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
            <Vignette offset={0.3} darkness={0.35} />
          </EffectComposer>
        )}
        {import.meta.env.DEV && <WalkHarness onStart={start} />}
      </Canvas>

      <div className="walk__reticle" />
      <header className="walk__hud">
        <a href="#/" className="walk__home">Whose Shanghai?</a>
        <span>Zhou Desheng · rickshaw puller</span>
        <span className="walk__time">30 May 1925 · Morning · Nanking Road</span>
      </header>

      {intro && <Intro onDone={() => setIntro(false)} />}
      {!intro && !locked && !inDialogue && (
        <div className="walk__intro">
          <b>Click to walk</b>
          <span>Mouse to look · WASD to walk · Shift to hurry · E to speak · Esc to release</span>
          {!done && <span className="walk__goal">A young man in a student’s cap is waiting on the pavement ahead.</span>}
          {done && <span className="walk__goal">Phase 1 ends here. The rest of Zhou’s day (the constable at Chekiang Road, the afternoon at Louza) comes next.</span>}
        </div>
      )}
      {near && !inDialogue && !done && <div className="walk__prompt"><kbd>E</kbd> Speak to the student</div>}

      {cur && (
        <div className="walk__sub" onClick={advance}>
          {cur.who && <p className="walk__who">{cur.who}</p>}
          <p className={`walk__line${cur.who ? '' : ' is-narr'}`}>{cur.text}</p>
          <div className="walk__meta"><Tag kind={cur.tag} />{!showChoices && <span>E / click to continue</span>}</div>
          {showChoices && (
            <div className="walk__choices">
              {beat!.choices!.map((c) => <button key={c.key} onClick={(e) => { e.stopPropagation(); choose(c.next) }}><kbd>{c.key}</kbd> {c.label}</button>)}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

/** Dev harness: __walk.goto(x, z, yawDeg), look(yawDeg, pitchDeg), step(s), talk(), state(). */
function WalkHarness({ onStart }: { onStart: () => void }) {
  const get = useThree((s) => s.get)
  const startRef = useRef(onStart)
  startRef.current = onStart
  useEffect(() => {
    // R3F 9 zeroes the clock on every setFrameloop(), so keep our own time and hold the loop while scripting
    let t = 0, held = false
    const hold = () => { if (!held) { get().setFrameloop('never'); held = true } }
    const release = () => { if (held) { get().setFrameloop('always'); held = false } }
    const step = (seconds: number, dt = 1 / 30) => {
      hold()
      const s = get()
      for (let i = 0; i < Math.max(1, Math.round(seconds / dt)); i++) { t += dt; s.advance(t) }
      return state()
    }
    const state = () => ({ me: [+fp.pos.x.toFixed(2), +fp.pos.z.toFixed(2)], chen: [+chen.pos.x.toFixed(2), +chen.pos.z.toFixed(2)], chenState: chen.state, dist: +Math.hypot(fp.pos.x - chen.pos.x, fp.pos.z - chen.pos.z).toFixed(2) })
    const goto = (x: number, z: number, yawDeg?: number) => { fp.pos.set(x, 0, z); if (yawDeg !== undefined) fp.yaw = (yawDeg * Math.PI) / 180; return step(0.1) }
    const look = (yawDeg: number, pitchDeg = 0) => { fp.yaw = (yawDeg * Math.PI) / 180; fp.pitch = (pitchDeg * Math.PI) / 180; return step(0.1) }
    const faceChen = () => { fp.yaw = Math.atan2(-(chen.pos.x - fp.pos.x), -(chen.pos.z - fp.pos.z)); fp.pitch = 0; return step(0.1) }
    const drawCalls = (frames = 20) => { const info = get().gl.info; step(0.2); info.autoReset = false; info.reset(); step(frames / 30); const r = { calls: Math.round(info.render.calls / frames), triangles: Math.round(info.render.triangles / frames) }; info.autoReset = true; return r }
    ;(window as unknown as Record<string, unknown>).__walk = { step, state, goto, look, faceChen, drawCalls, talk: () => startRef.current(), hold, release, fp, chen, keys: nav.keys }
    return () => { delete (window as unknown as Record<string, unknown>).__walk }
  }, [get])
  return null
}
