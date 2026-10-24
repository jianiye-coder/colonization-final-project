import { Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { Canvas, useThree } from '@react-three/fiber'
import { EffectComposer, N8AO, ToneMapping, Vignette } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'
import World from '../game/World'
import FirstPerson from './FirstPerson'
import ChenActor from './ChenActor'
import Population from './Population'
import LouzaSection, { LOUZA_RANGE } from './LouzaSection'
import Atmosphere, { AtmosphereGrade } from './Atmosphere'
import TramCar from './TramCar'
import Intro from './Intro'
import SignReader, { SIGN_TEXT } from './SignReader'
import { SCRIPT, TALK_DIST, chen, fp, resetScene, type Beat } from './scene'
import { nav } from '../lib/nav'
import { useGame } from '../lib/store'

const params = new URLSearchParams(location.search)
const GUIDE_KEY = 'ws-walk-guide-done'

/** First-visit coaching, one step at a time: look, walk, read a sign; then only the objective stays. */
type Guide = 'look' | 'walk' | 'read' | 'done'
const COACH: Record<Exclude<Guide, 'done'>, string> = {
  look: 'Move the mouse to look around',
  walk: 'W A S D to walk · hold Shift to hurry',
  read: 'The shop signs are in Chinese, as they were in 1925. Aim the dot at one and click to read it.',
}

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
  const [entered, setEntered] = useState(false) // has the pointer been locked at least once
  const [guide, setGuide] = useState<Guide>(() => (localStorage.getItem(GUIDE_KEY) ? 'done' : 'look'))
  const [signLook, setSignLook] = useState<string | null>(null)
  const [signRead, setSignRead] = useState<{ id: string; at: number } | null>(null)
  const progress = useRef({ yaw: fp.yaw, pitch: fp.pitch, look: 0, from: fp.pos.clone(), since: 0 })
  const beat: Beat | null = beatId ? SCRIPT[beatId] : null
  const inDialogue = !!beat
  const guideRef = useRef(guide); guideRef.current = guide
  const coachHeld = useRef(false); coachHeld.current = inDialogue || intro // the coaching clock stops while you're not walking

  useEffect(() => {
    useGame.getState().setPhase('morning'); resetScene(); nav.keys.clear()
    progress.current = { yaw: fp.yaw, pitch: fp.pitch, look: 0, from: fp.pos.clone(), since: 0 } // after the reset, not before
  }, [])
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
      if (fp.locked) setEntered(true)
      // coaching: each step completes when you've done it, counted only while you're actually in the street
      const g = progress.current
      if (fp.locked && !coachHeld.current) {
        g.look += Math.abs(fp.yaw - g.yaw) + Math.abs(fp.pitch - g.pitch)
        g.since += 0.25
      }
      g.yaw = fp.yaw; g.pitch = fp.pitch
      const s = guideRef.current
      let next: Guide = s
      if (s === 'look' && g.look > 0.9) next = 'walk'
      else if (s === 'walk' && fp.pos.distanceTo(g.from) > 2.5) next = 'read'
      else if (s === 'read' && g.since > 20) next = 'done' // nobody has to read a sign
      if (next !== s) { g.from.copy(fp.pos); g.since = 0; setGuide(next) }
    }, 250)
    return () => clearInterval(id)
  }, [])
  useEffect(() => { if (guide === 'done') localStorage.setItem(GUIDE_KEY, '1') }, [guide])

  const onLook = useCallback((id: string | null) => setSignLook(id), [])
  const onRead = useCallback((id: string) => { setSignRead({ id, at: performance.now() }); setGuide((s) => (s === 'read' ? 'done' : s)) }, [])
  useEffect(() => { // a translation stays up for a while, or until you look at another sign
    if (!signRead) return
    const id = setTimeout(() => setSignRead(null), 7000)
    return () => clearTimeout(id)
  }, [signRead])
  useEffect(() => { if (signLook && signRead && signLook !== signRead.id) setSignRead(null) }, [signLook, signRead])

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
        <Atmosphere />
        <Suspense fallback={null}>
          <World variant="street" exclude={LOUZA_RANGE} />
          <LouzaSection />
          <TramCar />
          <ChenActor />
        </Suspense>
        {/* the crowd streams in after the street (its own Suspense so the street never waits for it) */}
        {params.get('people') !== '0' && <Suspense fallback={null}><Population /></Suspense>}
        <FirstPerson paused={inDialogue || intro} />
        <SignReader onLook={onLook} onRead={onRead} paused={inDialogue || intro} />
        {params.get('debug') !== 'nofx' && (
          <EffectComposer multisampling={4} enableNormalPass={false}>
            <N8AO halfRes aoRadius={0.9} distanceFalloff={0.8} intensity={2.0} color="#2b1c12" quality="medium" />
            <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
            <AtmosphereGrade />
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

      {!intro && (
        <aside className={`walk__obj${done ? ' is-done' : ''}`}>
          <p className="walk__objk">{done ? 'Done for now' : 'What to do'}</p>
          {!done ? <>
            <b>Find a fare</b>
            <p>Your rickshaw’s rent is due tonight. Someone on the pavement ahead, on your left, is looking for a rickshaw. Walk up to him and press <kbd>E</kbd>.</p>
          </> : <>
            <b>Take your fare to Chekiang Road</b>
            <p>This is as far as the street goes for now. The constable at Chekiang Road and the afternoon at Louza come next.</p>
            <a className="walk__next" href="#/record">{locked ? 'Esc, then click: ' : ''}Read what was written about that afternoon →</a>
          </>}
        </aside>
      )}

      {!intro && !locked && !inDialogue && (
        <div className={`walk__intro${entered ? ' is-paused' : ''}`}>
          <b>{entered ? 'Paused' : 'You see Nanking Road through Zhou Desheng’s eyes'}</b>
          <span className="walk__click">{entered ? 'Click to go back into the street' : 'Click anywhere to step into the street'}</span>
        </div>
      )}
      {!intro && (
        <aside className="walk__keys" aria-label="Controls">
          <p className="walk__objk">Controls</p>
          <dl>
            <dt>Mouse</dt><dd>look around</dd>
            <dt>W A S D</dt><dd>walk</dd>
            <dt>Shift</dt><dd>run</dd>
            <dt>E</dt><dd>speak</dd>
            <dt>Click</dt><dd>read a sign</dd>
            <dt>Esc</dt><dd>free the mouse</dd>
          </dl>
        </aside>
      )}
      {!intro && locked && !inDialogue && guide !== 'done' && <div className="walk__coach" key={guide}>{COACH[guide]}</div>}

      {near && !inDialogue && !done && <div className="walk__prompt"><kbd>E</kbd> Speak to him</div>}
      {!(near && !done) && locked && !inDialogue && signLook && signLook !== signRead?.id && <div className="walk__prompt walk__prompt--sign">Click to read the sign</div>}
      {signRead && !inDialogue && (
        <div className="walk__sign" role="status">
          <p className="walk__signzh">{SIGN_TEXT[signRead.id].zh}</p>
          <p className="walk__signen">{SIGN_TEXT[signRead.id].en}</p>
          {SIGN_TEXT[signRead.id].note && <p className="walk__signnote">{SIGN_TEXT[signRead.id].note}</p>}
        </div>
      )}

      {cur && (
        <div className="walk__sub" onClick={advance}>
          {cur.who && <p className="walk__who">{cur.who}</p>}
          <p className={`walk__line${cur.who ? '' : ' is-narr'}`}>{cur.text}</p>
          <div className="walk__meta">{!showChoices && <span>E / click to continue</span>}</div>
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
