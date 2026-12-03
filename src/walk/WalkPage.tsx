import { Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { Canvas, useThree } from '@react-three/fiber'
import { EffectComposer, N8AO, ToneMapping, Vignette } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'
import World from '../game/World'
import FirstPerson from './FirstPerson'
import ChenActor from './ChenActor'
import Population from './Population'
import { InkEdges } from './PopulationInk'
import { PEOPLE_STYLE } from './PopulationCast'
import LouzaSection, { LOUZA_RANGE } from './LouzaSection'
import Atmosphere, { AtmosphereGrade } from './Atmosphere'
import TramCar from './TramCar'
import Intro from './Intro'
import SignReader, { SIGN_TEXT } from './SignReader'
import { SCRIPT, TALK_DIST, chen, fp, resetScene, type Beat } from './scene'
import Story, { type StoryEvent } from './Story'
import { AFTER, AFTERNOON_CARD, GATE_CHOICE, GATE_CHOICE_SECONDS, NOON, resetStory, story, type Cue, type GateAct, type Noon, type Stage } from './day'
import { murmur, stopAll, unlockAudio, volley } from './sound'
import { THE_DEAD } from './dead'
import { BHAG_AFTER, BHAG_AFTERNOON_CARD, BHAG_INTRO, BHAG_NOON, BHAG_SIGNED, BHAG_STATEMENT, ORDER, STATEMENT_TEXT, type BhagFire, type BhagNoon, type BhagSign } from './bhag'
import { BEHIND_LINE, CABLE_TEXT, HANDBILL, LETTER_TEXT, LYLE_AFTER, LYLE_AFTERNOON_CARD, LYLE_BEATS, LYLE_INTRO, LYLE_LETTER, LYLE_START, LYLE_WROTE, WU, type LyleAsk, type LyleNoon, type LyleWrote } from './lyle'
import { nav } from '../lib/nav'
import { useGame } from '../lib/store'

const params = new URLSearchParams(location.search)
/** Whose day (?as=bhag: Bhag Singh, the constable; ?as=lyle: Edward Lyle, the merchant; otherwise Zhou Desheng, the puller). Set before anything renders. */
const AS = params.get('as') === 'bhag' ? 'bhag' : params.get('as') === 'lyle' ? 'lyle' : 'zhou'
story.as = AS
const WHO = AS === 'bhag' ? { name: 'Bhag Singh', role: 'constable 263, Shanghai Municipal Police' } : AS === 'lyle' ? { name: 'Edward Lyle', role: 'merchant, Lyle, Gresham & Co.' } : { name: 'Zhou Desheng', role: 'rickshaw puller' }
const CARD = AS === 'bhag' ? BHAG_AFTERNOON_CARD : AS === 'lyle' ? LYLE_AFTERNOON_CARD : AFTERNOON_CARD
const GUIDE_KEY = 'ws-walk-guide-done'
export const STORY_KEY = 'ws-story' // what you did, for the record page: { as, noon, act, bhag, lyle }

const prefixed = (p: string, beats: Record<string, Beat>) => Object.fromEntries(Object.entries(beats).map(([k, b]) => [p + k, b]))
const BEATS: Record<string, Beat> = { ...SCRIPT, ...prefixed('noon.', NOON), ...prefixed('after.', AFTER), gate: GATE_CHOICE, ...prefixed('bhag.', BHAG_NOON), order: ORDER, ...prefixed('signed.', BHAG_SIGNED), ...prefixed('lyle.', LYLE_BEATS), 'lyle.after': LYLE_AFTER, ...prefixed('wrote.', LYLE_WROTE) }
/** Beats whose words depend on what you did earlier (Bhag Singh: whether you fired). */
const beatOf = (id: string): Beat | undefined =>
  id === 'bhag.after' ? BHAG_AFTER(story.bhag.fire ?? 'fire') : id === 'bhag.statement' ? BHAG_STATEMENT(story.bhag.fire ?? 'fire') : id === 'lyle.letter' ? LYLE_LETTER(story.lyle.noon) : BEATS[id]
const STREET_LIFE: Stage[] = ['morning', 'pull', 'checkpoint', 'post', 'stroll'] // the ordinary street; in the afternoon the crowd replaces it
const HUD_TIME: Record<Stage, string> = { post: 'Morning, Chekiang Road corner', stroll: 'Morning', office: 'Noon, Lyle, Gresham & Co.', morning: 'Morning', pull: 'Late morning', checkpoint: 'Noon', afternoon: 'Afternoon, 3.15 p.m.', gate: 'Afternoon, 3.35 p.m.', volley: 'Afternoon, 3.37 p.m.', after: 'Afternoon', photo: 'Afternoon' }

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
  const [intro, setIntro] = useState(params.get('intro') !== '0')
  const [entered, setEntered] = useState(false) // has the pointer been locked at least once
  const [guide, setGuide] = useState<Guide>(() => (localStorage.getItem(GUIDE_KEY) ? 'done' : 'look'))
  const [signLook, setSignLook] = useState<string | null>(null)
  const [signRead, setSignRead] = useState<{ id: string; at: number } | null>(null)
  const progress = useRef({ yaw: fp.yaw, pitch: fp.pitch, look: 0, from: fp.pos.clone(), since: 0 })
  const [stage, setStage] = useState<Stage>('morning')
  const [cue, setCue] = useState<Cue | null>(null) // a timed line in the afternoon: no key needed
  const [card, setCard] = useState(false) // the noon → afternoon card
  const [black, setBlack] = useState<string | null>(null) // a fade to black, with an optional line
  const [grey, setGrey] = useState(false)
  const [photo, setPhoto] = useState(false)
  const [gateLeft, setGateLeft] = useState(0)
  const beat: Beat | null = beatId ? beatOf(beatId) ?? null : null
  const inDialogue = !!beat
  const held = inDialogue || intro || card || !!black || photo || grey
  const guideRef = useRef(guide); guideRef.current = guide
  const coachHeld = useRef(false); coachHeld.current = held || (stage !== 'morning' && stage !== 'stroll') // the coaching clock stops while you're not walking
  const metWu = useRef(false)
  const go = useCallback((s: Stage) => { story.stage = s; story.t = 0; setStage(s) }, [])
  const heldRef = useRef(held); heldRef.current = held
  const introRef = useRef(intro); introRef.current = intro
  // every timer in the day's sequence is cleared if you leave mid-way (they write shared state)
  const timers = useRef<number[]>([])
  const later = useCallback((fn: () => void, ms: number) => { timers.current.push(window.setTimeout(fn, ms)) }, [])
  useEffect(() => () => { for (const id of timers.current.splice(0)) clearTimeout(id) }, [])
  /** Back into the street after a click or a key (both count as a gesture for pointer lock). */
  const relock = useCallback(() => { (document.querySelector('.walk canvas') as HTMLCanvasElement | null)?.requestPointerLock?.() }, [])

  useEffect(() => {
    useGame.getState().setPhase('morning'); resetScene(); resetStory(); nav.keys.clear()
    if (AS === 'bhag') { // on traffic duty at the corner, facing west down Nanking Road
      fp.pos.set(24, 0, -1.6); fp.yaw = Math.PI / 2; fp.pitch = -0.03
      chen.state = 'gone'; story.stage = 'post'; setStage('post')
    } else if (AS === 'lyle') { // at the door of the firm, by the Chekiang Road corner, facing west down the south pavement
      fp.pos.set(LYLE_START.x, 0.12, LYLE_START.z); fp.yaw = Math.PI / 2; fp.pitch = -0.03
      chen.state = 'gone'; story.stage = 'stroll'; setStage('stroll')
    }
    fp.eye = AS === 'lyle' ? 1.70 : 1.62 // design v2 §2: Lyle 1.70 m (module state: set on every visit)
    metWu.current = false
    progress.current = { yaw: fp.yaw, pitch: fp.pitch, look: 0, from: fp.pos.clone(), since: 0 } // after the reset, not before
    return () => stopAll()
  }, [])
  const shownAt = useRef(0) // each line stays at least 250 ms (review B6)

  // proximity + facing check for the prompt (4 Hz is plenty)
  useEffect(() => {
    const id = setInterval(() => {
      // who you can speak to: Chen Liang on Zhou's morning, Mr. Wu at his shop on Lyle's
      const target = AS === 'lyle' ? (story.stage === 'stroll' && !metWu.current ? WU : null) : story.stage === 'morning' ? chen.pos : null
      const dx = (target?.x ?? 1e9) - fp.pos.x, dz = (target?.z ?? 1e9) - fp.pos.z
      const d = Math.hypot(dx, dz)
      const ang = Math.atan2(-dx, -dz) - fp.yaw
      const facing = Math.abs(Math.atan2(Math.sin(ang), Math.cos(ang))) < 0.6
      setNear(!!target && d < TALK_DIST && facing)
      setLocked(fp.locked)
      setStage(story.stage) // Story.tsx moves the stage on by itself at the corner and at the gate
      // Esc in the crowd: the afternoon waits for you (the timed lines, the gate)
      // and Bhag Singh's morning waits until you are actually at your post (past the opening, the pointer locked)
      story.paused = !params.has('nopause') && ((!fp.locked && !heldRef.current && (story.stage === 'afternoon' || story.stage === 'gate')) || ((story.stage === 'post' || story.stage === 'stroll') && (introRef.current || !fp.locked)))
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

  const start = useCallback(() => {
    if (AS === 'lyle') { metWu.current = true; setNear(false); setBeatId('lyle.wu'); setLine(0); return }
    chen.state = 'talk'; setBeatId('hire'); setLine(0)
  }, [])

  // ---- the day, stage by stage (story.ts)
  const fadeThen = useCallback((ms: number, then: () => void, text: string | null = '') => {
    setBlack(text ?? '')
    later(() => { then(); later(() => setBlack(null), 350) }, ms)
  }, [later])
  const startPull = useCallback(() => fadeThen(900, () => {
    // on the road, facing east, Chen Liang behind you: traffic kept left, so eastbound is the north side (clear of the tram)
    fp.pos.set(4.5, 0, -3.1); fp.yaw = -Math.PI / 2; fp.pitch = -0.05
    chen.state = 'ride'; go('pull')
  }), [fadeThen, go])
  const startAfternoon = useCallback(() => {
    unlockAudio(); relock()
    setCard(false)
    if (AS === 'bhag') { fp.pos.set(-17.2, 0, -8.0); fp.yaw = Math.PI; fp.pitch = -0.04 } // in the line across the gateway, facing the street
    else if (AS === 'lyle') { fp.pos.set(3.5, 0.12, -7.4); fp.yaw = Math.PI / 2; fp.pitch = -0.02 } // on the north pavement east of the crowd, Mr. Chen beside you
    else { fp.pos.set(-1.5, 0, -2.2); fp.yaw = Math.PI / 2; fp.pitch = 0 } // in the road, facing west toward the station
    chen.state = 'speak'; go('afternoon')
  }, [go, relock])
  const toPhoto = useCallback(() => {
    localStorage.setItem(STORY_KEY, JSON.stringify({ as: AS, noon: story.noon, act: story.act, bhag: story.bhag, lyle: { noon: story.lyle.noon, ask: story.lyle.ask, wrote: story.lyle.wrote } }))
    murmur(0, 2); go('photo'); setPhoto(true)
  }, [go])
  const finish = useCallback(() => { // carry / stay: the street greys out, then the photograph
    setGrey(true)
    later(() => fadeThen(1200, () => { setGrey(false); toPhoto() }), 3500)
  }, [later, fadeThen, toPhoto])
  const finishFlee = useCallback(() => { // pull out: you hear it from Chekiang Road
    setBlack('From Chekiang Road, you hear the firing.')
    murmur(0, 1)
    later(() => volley({ distant: true }), 1600)
    later(() => { toPhoto(); later(() => setBlack(null), 400) }, 13000)
  }, [later, toPhoto])

  const advance = useCallback(() => {
    if (!beat || !beatId) return
    if (line < beat.lines.length - 1) { setLine(line + 1); return }
    if (beat.choices) return
    // end of a scene
    setBeatId(null); setLine(0); chen.talking = false
    if (beatId === 'take') { chen.state = 'attend'; startPull() }
    else if (beatId === 'bhag.search' || beatId === 'bhag.wave' || beatId === 'bhag.name') {
      story.bhag.noon = beatId.slice(5) as BhagNoon
      fadeThen(900, () => { chen.state = 'gone'; setCard(true) })
    } else if (beatId === 'bhag.after') fadeThen(1400, () => { setBeatId('bhag.statement'); setLine(0) }, 'Evening.')
    else if (beatId.startsWith('signed.')) fadeThen(1200, toPhoto) // from the charge room straight to the photograph (no grey street in between)
    else if (beatId === 'lyle.wu') fadeThen(1300, () => { go('office'); setBeatId('lyle.noon'); setLine(0) }, 'Noon.')
    else if (beatId === 'lyle.translate' || beatId === 'lyle.keep' || beatId === 'lyle.police') {
      story.lyle.noon = beatId.slice(5) as LyleNoon
      fadeThen(900, () => setCard(true))
    } else if (beatId === 'lyle.boy' || beatId === 'lyle.speak' || beatId === 'lyle.inside') {
      story.lyle.ask = beatId.slice(5) as LyleAsk
      fadeThen(700, () => { fp.pos.set(BEHIND_LINE.x, 0, BEHIND_LINE.z); fp.yaw = Math.PI; fp.pitch = -0.02; story.lyle.behind = true; relock() })
    } else if (beatId === 'lyle.after') fadeThen(1400, () => { setBeatId('lyle.letter'); setLine(0) }, 'Evening.')
    else if (beatId.startsWith('wrote.')) fadeThen(1200, toPhoto)
    else if (beatId.startsWith('noon.')) {
      story.noon = beatId.slice(5) as Noon
      fadeThen(900, () => { chen.state = 'gone'; setCard(true) }) // the card covers the street until you go on
    } else if (beatId === 'after.flee') finishFlee()
    else if (beatId.startsWith('after.')) finish()
  }, [beat, beatId, line, startPull, fadeThen, finish, finishFlee, toPhoto, go, relock])

  const choose = useCallback((next: string) => {
    const group = beatId?.startsWith('noon.') ? 'noon.' : beatId?.startsWith('after.') ? 'after.' : beatId?.startsWith('bhag.') ? 'bhag.' : ''
    unlockAudio()
    if (beatId === 'order') { story.bhag.fire = next as BhagFire; setBeatId(null); setLine(0); go('volley'); relock(); return }
    if (beatId === 'bhag.statement') { story.bhag.sign = next as BhagSign; setBeatId('signed.' + next); setLine(0); return }
    if (beatId === 'lyle.letter') { story.lyle.wrote = next as LyleWrote; setBeatId('wrote.' + next); setLine(0); return }
    if (beatId?.startsWith('lyle.')) { setBeatId('lyle.' + next); setLine(0); return }
    if (beatId === 'gate') { // the warning: stay (and the volley comes) or pull out
      setGateLeft(0)
      story.act = next === 'flee' ? 'flee' : null
      if (next === 'flee') { setBeatId('after.flee'); setLine(0) } else { setBeatId(null); setLine(0); go('volley'); relock() }
      return
    }
    if (beatId === 'after.ask') story.act = next as GateAct
    setBeatId(group + next); setLine(0)
  }, [beatId, go, relock])

  const onStory = useCallback((e: StoryEvent) => {
    if (e.kind === 'checkpoint') { if (AS === 'bhag') setBeatId('bhag.stop'); else { setStage('checkpoint'); setBeatId('noon.approach') } setLine(0) }
    else if (e.kind === 'cue') setCue(e.cue)
    else if (e.kind === 'gateChoice') { setCue(null); setLine(0); if (AS === 'bhag') setBeatId('order'); else { setBeatId('gate'); setGateLeft(GATE_CHOICE_SECONDS) } } // no clock on the order to fire
    else if (e.kind === 'after') { setBeatId(AS === 'bhag' ? 'bhag.after' : AS === 'lyle' ? 'lyle.after' : 'after.ask'); setLine(0) }
    else if (e.kind === 'rowe') { setCue(null); setBeatId('lyle.gate'); setLine(0) }
  }, [])
  useEffect(() => { // a timed line stays up a few seconds; his jaw moves while it's his
    chen.talking = !!cue?.talk
    if (!cue) return
    const id = setTimeout(() => { setCue(null); chen.talking = false }, 5600)
    return () => clearTimeout(id)
  }, [cue])
  useEffect(() => { // the crowd decides for you if you don't
    if (gateLeft <= 0 || beatId !== 'gate') return
    const id = setTimeout(() => { if (gateLeft <= 1) choose('stay'); else setGateLeft(gateLeft - 1) }, 1000)
    return () => clearTimeout(id)
  }, [gateLeft, beatId, choose])
  useEffect(() => { // card: continue with a key
    if (!card) return
    const k = (e: KeyboardEvent) => { if (e.code === 'Space' || e.code === 'Enter' || e.code === 'KeyE') { e.preventDefault(); startAfternoon() } }
    const id = setTimeout(() => window.addEventListener('keydown', k), 600)
    return () => { clearTimeout(id); window.removeEventListener('keydown', k) }
  }, [card, startAfternoon])
  useEffect(() => {
    if (!import.meta.env.DEV) return
    ;(window as unknown as Record<string, unknown>).__story = { story, startPull, startAfternoon, go, choose: (k: string) => choose(k), advance: () => advance(), beat: () => beatId, line: () => line }
  }, [startPull, startAfternoon, go, choose, advance, beatId, line])

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.repeat || intro) return
      if (e.code === 'KeyE' || e.code === 'Space' || e.code === 'Enter') {
        if (inDialogue && performance.now() - shownAt.current < 250) { e.preventDefault(); return }
        if (!inDialogue && near && !heldRef.current) { unlockAudio(); start() }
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
  }, [inDialogue, near, start, advance, choose, beat, line, intro])

  const showChoices = beat && line === beat.lines.length - 1 && beat.choices

  return (
    <div className={`walk${grey ? ' is-grey' : ''}`}>
      <Canvas shadows="percentage" dpr={[1, 1.75]} camera={{ fov: 58, near: 0.05, far: 600, position: [fp.pos.x, fp.eye, fp.pos.z] }}>
        <Atmosphere />
        <Suspense fallback={null}>
          <World variant="street" exclude={LOUZA_RANGE} />
          <LouzaSection />
          <TramCar />
          <ChenActor />
        </Suspense>
        {/* the crowd streams in after the street (its own Suspense so the street never waits for it) */}
        {params.get('people') !== '0' && STREET_LIFE.includes(stage) && <Suspense fallback={null}><Population /></Suspense>}
        <Suspense fallback={null}><Story onEvent={onStory} /></Suspense>
        <FirstPerson paused={held} lockMove={(AS === 'bhag' && ['post', 'afternoon', 'gate', 'volley', 'after'].includes(stage)) || (AS === 'lyle' && (stage === 'office' || story.lyle.behind))} />
        <SignReader onLook={onLook} onRead={onRead} paused={held} />
        {params.get('debug') !== 'nofx' && (
          <EffectComposer multisampling={4} enableNormalPass={false}>
            <N8AO halfRes aoRadius={0.9} distanceFalloff={0.8} intensity={2.0} color="#2b1c12" quality="medium" />
            <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
            <AtmosphereGrade />
            {PEOPLE_STYLE !== 'real' ? <InkEdges /> : <></>}
            <Vignette offset={0.3} darkness={0.35} />
          </EffectComposer>
        )}
        {import.meta.env.DEV && <WalkHarness onStart={start} />}
      </Canvas>

      <div className="walk__reticle" />
      <header className="walk__hud">
        <a href="#/" className="walk__home">Whose Shanghai?</a>
        <span>{WHO.name} · {WHO.role}</span>
        <span className="walk__time">30 May 1925 · {HUD_TIME[stage]} · Nanking Road</span>
      </header>

      {intro && <Intro onDone={() => setIntro(false)} who={AS === 'bhag' ? BHAG_INTRO : AS === 'lyle' ? LYLE_INTRO : undefined} />}

      {!intro && !photo && ['morning', 'pull', 'checkpoint', 'post', 'stroll', 'afternoon', 'gate'].includes(stage) && (
        <aside className="walk__obj">
          <p className="walk__objk">What to do</p>
          {stage === 'post' && <>
            <b>Search the rickshaws</b>
            <p>Sergeant Rowe’s order: look under the seat of every rickshaw that comes past. Stay at the corner; they come to you.</p>
          </>}
          {AS === 'bhag' && (stage === 'afternoon' || stage === 'gate') && <>
            <b>In the line at the gate</b>
            <p>Hold your place. You can look around, but not move.</p>
          </>}
          {stage === 'morning' && <>
            <b>Find a fare</b>
            <p>Your rickshaw’s rent is due tonight. Someone on the pavement ahead, on your left, is looking for a rickshaw. Walk up to him and press <kbd>E</kbd>.</p>
          </>}
          {(stage === 'pull' || stage === 'checkpoint') && <>
            <b>Take him to the Chekiang Road corner</b>
            <p>Pull him east along Nanking Road (<kbd>W</kbd>). Your passenger, and his bundle, are in the seat behind you.</p>
          </>}
          {stage === 'stroll' && <>
            <b>See Mr. Wu yourself</b>
            <p>The comprador’s biggest dealer is holding back his order. His piece-goods shop is at the Louza end of Nanking Road, on this side. Walk there and press <kbd>E</kbd>.</p>
          </>}
          {AS === 'lyle' && (stage === 'afternoon' || stage === 'gate') && (story.lyle.behind ? <>
            <b>Behind the line</b>
            <p>You stay where the sergeant put you.</p>
          </> : <>
            <b>Outside Louza Police Station</b>
            <p>Mr. Chen’s brother is the one speaking. The sergeant at the gate knows you: walk up to him.</p>
          </>)}
          {AS === 'zhou' && (stage === 'afternoon' || stage === 'gate') && <>
            <b>Outside Louza Police Station</b>
            <p>Find Chen Liang in the crowd, and stay close to him.</p>
          </>}
        </aside>
      )}

      {!held && !locked && (
        <div className={`walk__intro${entered ? ' is-paused' : ''}`}>
          <b>{entered ? 'Paused' : `You see Nanking Road through ${WHO.name}’s eyes`}</b>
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
      {!held && locked && (stage === 'morning' || stage === 'stroll') && guide !== 'done' && <div className="walk__coach" key={guide}>{COACH[guide]}</div>}

      {near && !held && <div className="walk__prompt"><kbd>E</kbd> {AS === 'lyle' ? 'Speak to Mr. Wu' : 'Speak to him'}</div>}
      {!near && locked && !held && signLook && signLook !== signRead?.id && <div className="walk__prompt walk__prompt--sign">Click to read the sign</div>}
      {signRead && !inDialogue && (
        <div className="walk__sign" role="status">
          <p className="walk__signzh">{SIGN_TEXT[signRead.id].zh}</p>
          <p className="walk__signen">{SIGN_TEXT[signRead.id].en}</p>
          {SIGN_TEXT[signRead.id].note && <p className="walk__signnote">{SIGN_TEXT[signRead.id].note}</p>}
        </div>
      )}

      {(beatId === 'bhag.statement' || beatId?.startsWith('signed.')) && (
        <div className="walk__evening" aria-hidden>
          {(beatId !== 'bhag.statement' || line >= 2) && (
            <div className="walk__paper">
              <p>{STATEMENT_TEXT}</p>
              <p className="walk__sigline">{beatId === 'signed.sign' ? <><span className="walk__gurmukhi">ਭਾਗ ਸਿੰਘ</span> BHAG SINGH</> : beatId === 'signed.refuse' ? <i>Declined to sign. To be charged with disobedience of orders. J.R.</i> : 'Signed: ____________________'}</p>
            </div>
          )}
        </div>
      )}
      {stage === 'office' && ( // noon at your desk: Chen Liang's handbill (and, if Mr. Chen reads it to you, what it says)
        <div className="walk__evening walk__office" aria-hidden>
          {(beatId !== 'lyle.noon' || line >= 3) && (
            <div className="walk__handbill">
              <div className="walk__hbcols">{HANDBILL.cols.map((c) => <p key={c}>{c}</p>)}<p className="walk__hbprinter">{HANDBILL.printer}</p></div>
              {(beatId === 'lyle.translate' || story.lyle.noon === 'translate') && <p className="walk__hben">{HANDBILL.en}</p>}
            </div>
          )}
        </div>
      )}
      {(beatId === 'lyle.letter' || beatId?.startsWith('wrote.')) && (
        <div className="walk__evening" aria-hidden>
          {(beatId !== 'lyle.letter' || line >= 1) && (
            <div className="walk__paper walk__letter">
              {beatId === 'wrote.cable' ? <p className="walk__cable">{CABLE_TEXT}</p> : <>
                <p className="walk__letterhead">LYLE, GRESHAM &amp; CO. · NANKING ROAD · SHANGHAI</p>
                <p>{LETTER_TEXT(story.lyle.noon)}</p>
                {beatId === 'wrote.paper' && <p className="walk__sigline"><i>Printed in the Settlement Times, Monday, 1 June, under Correspondence.</i></p>}
                {beatId === 'wrote.council' && <p className="walk__sigline"><i>Received, Secretary’s Office, S.M.C. Copy to C.P.</i></p>}
              </>}
            </div>
          )}
        </div>
      )}
      {cur && (
        <div className="walk__sub" onClick={advance}>
          {cur.who && <p className="walk__who">{cur.who}</p>}
          <p className={`walk__line${cur.who ? '' : ' is-narr'}`}>{cur.text}</p>
          <div className="walk__meta">{!showChoices && <span>E / click to continue</span>}{beatId === 'gate' && gateLeft > 0 && <span>The crowd is still pushing… {gateLeft}</span>}</div>
          {showChoices && (
            <div className="walk__choices">
              {beat!.choices!.map((c) => <button key={c.key} onClick={(e) => { e.stopPropagation(); choose(c.next) }}><kbd>{c.key}</kbd> {c.label}</button>)}
            </div>
          )}
        </div>
      )}
      {!cur && cue && (
        <div className="walk__sub is-cue" aria-live="polite">
          {cue.who && <p className="walk__who">{cue.who}</p>}
          <p className={`walk__line${cue.who ? '' : ' is-narr'}`}>{cue.text}</p>
        </div>
      )}

      {card && (
        <div className="walk__card" onClick={startAfternoon}>
          <p className="intro__kicker">{CARD.kicker}</p>
          <h2>{CARD.title}</h2>
          {CARD.text.map((p, i) => <p key={i}>{p}</p>)}
          <button className="intro__next">Continue →</button>
        </div>
      )}
      <div className={`walk__black${black !== null ? ' is-on' : ''}`} aria-hidden={black === null}>{black && <p>{black}</p>}</div>
      {photo && <Aftermath />}
    </div>
  )
}

/** After the firing: the photograph, then the real dead, named before any fictional record. */
function Aftermath() {
  const [step, setStep] = useState(0)
  useEffect(() => { const id = setTimeout(() => setStep(1), 9000); return () => clearTimeout(id) }, [])
  return (
    <div className="walk__after">
      {step === 0 && THE_DEAD.photo && (
        <figure className="walk__photo" onClick={() => setStep(1)}>
          <img src={THE_DEAD.photo.src} alt={THE_DEAD.photo.alt} />
          <figcaption>{THE_DEAD.photo.caption}<span>{THE_DEAD.photo.credit}</span></figcaption>
        </figure>
      )}
      {(step === 1 || !THE_DEAD.photo) && (
        <section className="walk__dead">
          <p className="intro__kicker">30 May 1925 · Louza Police Station</p>
          {THE_DEAD.text.map((p, i) => <p key={i} className="walk__deadp" style={{ animationDelay: `${0.3 + i * 0.6}s` }}>{p}</p>)}
          {THE_DEAD.names.length > 0 && (
            <ul className="walk__names">{THE_DEAD.names.map((n) => <li key={n.en}><b>{n.zh}</b> {n.en}<span>{n.who}</span></li>)}</ul>
          )}
          <p className="walk__deadnote">{THE_DEAD.namesNote}</p>
          <p className="walk__deadp walk__coda">{AS === 'bhag' ? 'Bhag Singh, Sergeant Rowe and Chen Liang are invented.' : AS === 'lyle' ? 'Edward Lyle, his firm, Mr. Chen, Mr. Wu, Sergeant Rowe and Chen Liang are invented.' : 'Zhou Desheng and Chen Liang are invented.'} These people were not.</p>
          <p className="walk__deadsrc">{THE_DEAD.source}</p>
          <a className="intro__next walk__torecord" href="#/record">Read what was written about that afternoon →</a>
        </section>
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
