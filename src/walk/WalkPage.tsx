import { Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { Canvas, useThree } from '@react-three/fiber'
import { EffectComposer, N8AO, ToneMapping, Vignette } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'
import World from '../game/World'
import FirstPerson from './FirstPerson'
import ChenActor from './ChenActor'
import TalkMarker from './TalkMarker'
import Population from './Population'
import { InkEdges } from './PopulationInk'
import { PEOPLE_STYLE } from './PopulationCast'
import LouzaSection, { LOUZA_RANGE } from './LouzaSection'
import Office, { OFFICE, OFFICE_SEAT } from './Office'
import WuHandbill from './WuHandbill'
import ChargeRoom, { CHARGE, CHARGE_STAND } from './ChargeRoom'
import Atmosphere, { AtmosphereGrade } from './Atmosphere'
import SpeakerFocus, { speaker } from './SpeakerFocus'
import TramCar from './TramCar'
import TramTracks from './TramTracks'
import Intro from './Intro'
import { SCRIPT, TALK_DIST, chen, fp, resetScene, type Beat } from './scene'
import Story, { type StoryEvent } from './Story'
import { AFTER, AFTERNOON_CARD, GATE_CHOICE, GATE_CHOICE_SECONDS, LANE, NOON, resetStory, story, type Cue, type GateAct, type Noon, type Stage, GATEPOST } from './day'
import { chant, holdSound, murmur, stopAll, unlockAudio, volley } from './sound'
import { holdVoice, onVoicesOff, setVoicesOff, speak, stopVoice, voiceSeconds, voicesOff } from './voice'
import Aftermath, { deadSeen, markDeadSeen } from './Aftermath'
import { BHAG_AFTER, BHAG_AFTERNOON_CARD, BHAG_INTRO, BHAG_NOON, BHAG_SIGNED, BHAG_STATEMENT, ORDER, STATEMENT_TEXT, type BhagFire, type BhagNoon, type BhagSign, POST_RICKSHAW_AT } from './bhag'
import { CABLE_TEXT, HANDBILL, LETTER_TEXT, LYLE_AFTER, LYLE_AFTERNOON_CARD, LYLE_BEATS, LYLE_INTRO, LYLE_LETTER, LYLE_START, LYLE_WROTE, WU, type LyleAsk, type LyleNoon, type LyleWrote, ROWE_HEARS_AT } from './lyle'
import { nav } from '../lib/nav'
import { useGame } from '../lib/store'
import { glSupport } from '../lib/webgl'
import { GLBoundary, GLNotice } from '../ui/GLNotice'

const params = new URLSearchParams(location.search)
/** Whose day (?as=bhag: Bhag Singh, the constable; ?as=lyle: Edward Lyle, the merchant; otherwise Zhou Desheng, the puller). Set before anything renders. */
const AS = params.get('as') === 'bhag' ? 'bhag' : params.get('as') === 'lyle' ? 'lyle' : 'zhou'
story.as = AS
const WHO = AS === 'bhag' ? { name: 'Bhag Singh', role: 'constable 263, Shanghai Municipal Police' } : AS === 'lyle' ? { name: 'Edward Lyle', role: 'merchant, Lyle, Gresham & Co.' } : { name: 'Zhou Desheng', role: 'rickshaw puller' }
/** Who a subtitle names (display only; voice keys keep the script's name): Chen Liang is "Mr. Chen's brother" to
 * Lyle, who never asks his name, and "the student" to Bhag unless he wrote the name down (clarity review: the label
 * gave a name nobody had said, and beside "Mr. Chen" read as one man). */
const shownWho = (w: string) => w !== 'Chen Liang' ? w : AS === 'lyle' ? 'Mr. Chen’s brother' : AS === 'zhou' || story.bhag.noon !== 'name' ? 'The student' : w // nobody tells Zhou his name
const CARD = AS === 'bhag' ? BHAG_AFTERNOON_CARD : AS === 'lyle' ? LYLE_AFTERNOON_CARD : AFTERNOON_CARD
export const STORY_KEY = 'ws-story' // what you did, for the record page: { as, noon, act, bhag, lyle }

const prefixed = (p: string, beats: Record<string, Beat>) => Object.fromEntries(Object.entries(beats).map(([k, b]) => [p + k, b]))
const BEATS: Record<string, Beat> = { ...SCRIPT, ...prefixed('noon.', NOON), ...prefixed('after.', AFTER), gate: GATE_CHOICE, ...prefixed('bhag.', BHAG_NOON), order: ORDER, ...prefixed('signed.', BHAG_SIGNED), ...prefixed('lyle.', LYLE_BEATS), 'lyle.after': LYLE_AFTER, ...prefixed('wrote.', LYLE_WROTE) }
/** Beats whose words depend on what you did earlier (Bhag Singh: whether you fired). */
const beatOf = (id: string): Beat | undefined =>
  id === 'bhag.after' ? BHAG_AFTER(story.bhag.fire ?? 'fire') : id === 'bhag.statement' ? BHAG_STATEMENT(story.bhag.fire ?? 'fire') : id === 'lyle.letter' ? LYLE_LETTER(story.lyle.noon) : BEATS[id]
/** Bhag Singh's corner (where his morning starts): he can step about, not leave it; the rickshaw stops within reach. */
const AFTERNOON_STAGES: Stage[] = ['afternoon', 'gate', 'volley', 'after', 'photo']
const ESCAPE_RUN = { x: 1, z: 0.1, speed: 3.6 } // east, away from the gate, drifting toward the middle of the road; a puller's run
const BHAG_POST = { x: 24, z: -1.6, r: 3 }
const STREET_LIFE: Stage[] = ['morning', 'pull', 'checkpoint', 'post', 'stroll'] // the ordinary street; in the afternoon the crowd replaces it
const HUD_TIME: Record<Stage, string> = { post: 'Late morning, Chekiang Road corner', stroll: 'Morning', office: 'Noon, Lyle, Gresham & Co.', morning: 'Morning', pull: 'Late morning', checkpoint: 'Noon', afternoon: 'Afternoon, 3.15 p.m.', gate: 'Afternoon, 3.35 p.m.', volley: 'Afternoon, 3.37 p.m.', after: 'Afternoon', photo: 'Afternoon' }

/** First-visit coaching, one step at a time: look, walk; then only the objective stays. */
type Guide = 'look' | 'done' // (no arrow-key / Shift tip in the middle of the screen: the Controls panel has the keys; Jenny)
const COACH: Record<Exclude<Guide, 'done'>, string> = {
  look: 'Move the mouse to look around',
}

/**
 * Design v2, Phase 1 slice (#/walk): Nanking Road in first person as Zhou Desheng, the rickshaw puller,
 * on the morning of 30 May 1925. Walk up to Chen Liang; he notices you, turns, and hires you.
 */
export default function WalkPage() {
  const [beatId, setBeatId] = useState<string | null>(null)
  const [line, setLine] = useState(0)
  const [near, setNear] = useState(false)
  const [onDuty, setOnDuty] = useState(false) // Bhag pushing at the edge of his post: say why he stops
  const [cartComing, setCartComing] = useState(false) // Bhag's morning: the rickshaw you are to search is on its way to the corner
  const [roweReady, setRoweReady] = useState(false) // Lyle's afternoon: the sergeant is free to hear you (the marker shows then, not before)
  const [locked, setLocked] = useState(false)
  const [intro, setIntro] = useState(params.get('intro') !== '0')
  const [entered, setEntered] = useState(false) // has the pointer been locked at least once
  const [guide, setGuide] = useState<Guide>('look') // the look / walk tips at the start of every day (Jenny: not only the first time in a browser)
  const progress = useRef({ yaw: fp.yaw, pitch: fp.pitch, look: 0, from: fp.pos.clone(), since: 0 })
  const [stage, setStage] = useState<Stage>('morning')
  const [cue, setCue] = useState<Cue | null>(null) // a timed line in the afternoon: no key needed
  const [card, setCard] = useState(false) // the noon → afternoon card
  const [black, setBlack] = useState<string | null>(null) // a fade to black, with an optional line
  const [grey, setGrey] = useState(false)
  const [photo, setPhoto] = useState(false)
  const [escape, setEscape] = useState(false) // Zhou carrying Chen Liang away: you run east on your own (FirstPerson run)
  const [gateLeft, setGateLeft] = useState(0)
  const [gl] = useState(glSupport) // 'none': a notice instead of the street; 'lite': no shadows, post effects or retina pixels
  const lite = gl === 'lite'
  const [glLost, setGlLost] = useState(false) // the GPU dropped the page (out of memory): say so, don't leave a frozen street
  const beat: Beat | null = beatId ? beatOf(beatId) ?? null : null
  const inDialogue = !!beat
  const held = inDialogue || intro || card || !!black || photo || grey
  const guideRef = useRef(guide); guideRef.current = guide
  const coachHeld = useRef(false); coachHeld.current = held || (stage !== 'morning' && stage !== 'stroll' && stage !== 'post') // the coaching clock stops while you're not walking
  const metWu = useRef(false)
  const go = useCallback((s: Stage) => { story.stage = s; story.t = 0; setStage(s) }, [])
  // the sun and the tram follow the time of day: low in the west-south-west from the afternoon on (the shooting was at ~15:40)
  useEffect(() => { useGame.getState().setPhase(AFTERNOON_STAGES.includes(stage) ? 'afternoon' : 'morning') }, [stage])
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
      fp.pos.set(24, 0, -1.6); fp.yaw = 2.4; fp.pitch = -0.03 // turned toward the sergeant across the road; he points you down the road west, where the rickshaws come from
      chen.state = 'gone'; story.stage = 'post'; setStage('post')
    } else if (AS === 'lyle') { // at the door of the firm, by the Chekiang Road corner, facing west down the south pavement
      fp.pos.set(LYLE_START.x, 0.12, LYLE_START.z); fp.yaw = Math.PI / 2; fp.pitch = -0.03
      chen.state = 'hand'; story.stage = 'stroll'; setStage('stroll') // handing out leaflets across the road (LEAFLETER)
    }
    fp.eye = AS === 'lyle' ? 1.70 : 1.62 // design v2 §2: Lyle 1.70 m (module state: set on every visit)
    metWu.current = false
    progress.current = { yaw: fp.yaw, pitch: fp.pitch, look: 0, from: fp.pos.clone(), since: 0 } // after the reset, not before
    return () => { stopAll(); stopVoice() }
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
      // (player feedback: hard to find and hard to catch) a little further off, and roughly facing them, not dead on
      const facing = Math.abs(Math.atan2(Math.sin(ang), Math.cos(ang))) < 1.0
      setNear(!!target && d < TALK_DIST + 0.7 && facing)
      setRoweReady(AS === 'lyle' && story.stage === 'afternoon' && story.t > ROWE_HEARS_AT - 3)
      setCartComing(AS === 'bhag' && story.stage === 'post' && story.t > POST_RICKSHAW_AT && !story.bhag.noon)
      setOnDuty(AS === 'bhag' && performance.now() - story.tetherAt < 1800)
      setLocked(fp.locked)
      setStage(story.stage) // Story.tsx moves the stage on by itself at the corner and at the gate
      // Esc, anywhere in the street (Jenny: the story pauses too, not only in the crowd): the clock, the timed lines, the
      // run, the voice and the street's sound all wait for you; a line or a choice on screen (mouse free) is not a pause.
      // Bhag Singh's morning and Lyle's walk wait until you are actually in the street (past the opening, the pointer locked)
      const was = story.paused
      story.paused = !params.has('nopause') && ((!fp.locked && !heldRef.current) || ((story.stage === 'post' || story.stage === 'stroll') && (introRef.current || !fp.locked)))
      if (story.paused !== was) { holdSound(story.paused && !heldRef.current); holdVoice(story.paused && !heldRef.current) }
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
      if (s === 'look' && g.look > 0.9) next = 'done'
      if (next !== s) { g.from.copy(fp.pos); g.since = 0; setGuide(next) }
    }, 250)
    return () => clearInterval(id)
  }, [])

  const cur = beat?.lines[line]
  const bhagEvening = AS === 'bhag' && (beatId === 'bhag.statement' || !!beatId?.startsWith('signed.')) // the charge room
  const lyleEvening = AS === 'lyle' && (beatId === 'lyle.letter' || !!beatId?.startsWith('wrote.')) // the office by lamplight
  useEffect(() => { chen.talking = !!cur?.talk; shownAt.current = performance.now() }, [cur])
  // who is speaking (SpeakerFocus lights them and darkens the street round them); a timed line counts too
  useEffect(() => { speaker.who = cur?.who ?? cue?.who ?? '' }, [cur, cue])
  // Mr. Wu turns to the handbill on his shutter while he says so, and while you look at it
  useEffect(() => { story.wuNod = beatId === 'lyle.wu' && !!cur && (cur.text.includes('nods at a printed sheet') || cur.text.startsWith('The sheet is in Chinese')) }, [beatId, cur])
  // the hire: as the narration says, he hurries to your rickshaw at the kerb and sits in it
  useEffect(() => { if (beatId === 'hire' && line === 1 && chen.state === 'talk') chen.state = 'board' }, [beatId, line])
  // "He walks you through the gate himself": the walk starts as that line is read (Story moves the sergeant and you)
  useEffect(() => {
    if ((beatId === 'lyle.boy' || beatId === 'lyle.speak' || beatId === 'lyle.inside') && beat && line === beat.lines.length - 1 && !story.lyle.behind && !story.lyle.escort) story.lyle.escort = { s: 0 }
  }, [beatId, line, beat])
  // Bhag at the corner: "You lift the corner of the cushion an inch. Printed paper." / "Under the cushion, a cloth bundle"
  useEffect(() => {
    if (AS !== 'bhag') return
    const kind = beatId === 'bhag.wave' ? (line === 0 ? 'corner' : 'down') : beatId === 'bhag.search' ? (line === 0 ? 'up' : 'taken') : null
    if (!kind) story.bhag.lift = null
    else if (story.bhag.lift?.kind !== kind) story.bhag.lift = { kind, t: 0 }
  }, [beatId, line])
  // the line on screen, for the street (Story stages what it says: the constable at your seat, the sergeant looking away, his nod)
  useEffect(() => { story.beat = beatId ?? ''; story.line = line }, [beatId, line])
  // he gets down out of the rickshaw, and walks off, when the lines say so (Zhou's noon; Bhag's corner); the rickshaw Bhag waves on goes
  useEffect(() => {
    const down = (then: 'talk' | 'leave' | 'board') => {
      if (chen.state === 'ride') { chen.state = 'alight'; chen.next = then }
      else if (chen.state === 'alight') chen.next = then
      else if (chen.state === 'talk') chen.state = then
    }
    const at = `${beatId}:${line}`
    if (at === 'noon.hide:1' || at === 'noon.hand:1') down('talk') // "Stop. Get down." / "Chen Liang is told to go."
    else if (at === 'noon.hide:3') down('board') // waved on: back into the seat
    else if (at === 'noon.hand:2' || at === 'noon.lane:3' || at === 'bhag.search:3') down('leave') // and off along the pavement, into the crowd (ChenActor picks the side)
    if (AS === 'bhag' && story.release === null && (at === 'bhag.wave:2' || at === 'bhag.name:3')) story.release = story.t
    if (story.fetch === null && (at === 'bhag.after:3' || at === 'after.stay:0')) story.fetch = story.t // his classmates come for him
  }, [beatId, line])
  useEffect(() => { story.roweSays = cur?.who === 'Sergeant Rowe' || cue?.who === 'Sergeant Rowe' }, [cur, cue])
  // after the firing: "You had better go home, Mr. Lyle. I'll see you out." and he walks you out past the east pier
  useEffect(() => { if (beatId === 'lyle.after' && cur?.who === 'Sergeant Rowe' && !story.lyle.escort?.out) story.lyle.escort = { s: 0, out: true } }, [beatId, cur])
  useEffect(() => { if (cur) speak(cur.who, cur.text); else if (beatId === null) stopVoice() }, [cur, beatId])
  const [voiceOff, setVoiceOff] = useState(voicesOff)
  useEffect(() => onVoicesOff(setVoiceOff), [])

  const start = useCallback(() => {
    if (AS === 'lyle') { metWu.current = true; setNear(false); setBeatId('lyle.wu'); setLine(0); return }
    chen.state = 'talk'; setBeatId('hire'); setLine(0)
  }, [])

  // ---- the day, stage by stage (story.ts)
  const fadeThen = useCallback((ms: number, then: () => void, text: string | null = '') => {
    setBlack(text ?? '')
    later(() => { then(); later(() => setBlack(null), 350) }, ms)
  }, [later])
  // Zhou's lane: "Before the corner you turn into the mouth of a lane and stop" (a short fade into it); after the throw, back to the
  // corner, where the constable searches your seat
  useEffect(() => {
    if (beatId === 'noon.lane' && line === 0) fadeThen(600, () => { fp.pos.set(LANE.stand.x, 0, LANE.stand.z); fp.yaw = 0.1; fp.pitch = -0.05 })
    if (beatId === 'noon.lane' && line === 2) later(() => fadeThen(500, () => { fp.pos.set(20.8, 0, -3.1); fp.yaw = -Math.PI / 2; fp.pitch = -0.05 }), 1400)
  }, [beatId, line, fadeThen, later])
  // pulling out at the warning: "You push back through the crowd to the kerb, turn the shafts, and pull for Chekiang Road"
  useEffect(() => {
    if (beatId !== 'after.flee' || line !== 0 || story.escape) return
    fadeThen(700, () => { fp.pos.set(1.0, 0, -4.25); fp.yaw = -Math.PI / 2; fp.pitch = -0.03; story.escape = true; setEscape(true) })
  }, [beatId, line, fadeThen])
  // Zhou's 'stay': "When you get back to the kerb, your rickshaw is on its side and a shaft is split" (under a short fade, beside it)
  useEffect(() => {
    if (beatId !== 'after.stay' || line !== 1 || story.tipped) return
    fadeThen(600, () => { fp.pos.set(-3.0, 0, -1.3); fp.yaw = Math.atan2(-2.8, 2.95); fp.pitch = -0.22; story.tipped = true })
  }, [beatId, line, fadeThen])
  const startPull = useCallback(() => fadeThen(900, () => {
    // on the road, facing east, Chen Liang behind you: traffic kept left, so eastbound is the north side (clear of the tram)
    fp.pos.set(4.5, 0, -3.1); fp.yaw = -Math.PI / 2; fp.pitch = -0.05
    chen.state = 'ride'; go('pull')
  }), [fadeThen, go])
  const startAfternoon = useCallback(() => {
    unlockAudio(); relock()
    setCard(false)
    if (AS === 'bhag') { fp.pos.set(-17.2, 0, -8.0); fp.yaw = Math.PI; fp.pitch = -0.04 } // in the line across the gateway, facing the street
    else if (AS === 'lyle') { fp.pos.set(3.5, 0.12, -7.4); fp.yaw = Math.PI / 2; fp.pitch = -0.02; fp.eye = 1.70 } // (down from the office) // on the north pavement east of the crowd, Mr. Chen beside you
    else { fp.pos.set(-1.5, 0, -2.2); fp.yaw = Math.PI / 2; fp.pitch = 0 } // in the road, facing west toward the station
    chen.state = 'speak'; go('afternoon')
  }, [go, relock])
  const toPhoto = useCallback(() => {
    localStorage.setItem(STORY_KEY, JSON.stringify({ as: AS, noon: story.noon, act: story.act, bhag: story.bhag, lyle: { noon: story.lyle.noon, ask: story.lyle.ask, wrote: story.lyle.wrote } }))
    // the photograph and the names of the dead after the first day of a session; after the next ones, straight to
    // the record (which can open them again)
    if (deadSeen()) { location.hash = '#/record'; return }
    markDeadSeen()
    murmur(0, 2); go('photo'); setPhoto(true)
  }, [go])
  /** Pause screen: leave the street now. Whatever is under way stops; the day ends the way every day does, with the
   * photograph and the names of the dead, then the record (choices not yet made take the record page's defaults). */
  const endDay = useCallback(() => {
    for (const id of timers.current.splice(0)) clearTimeout(id)
    stopVoice(); setCue(null); setBeatId(null); setLine(0); setGateLeft(0); setCard(false); setGrey(false); setBlack(null)
    chen.talking = false
    toPhoto()
  }, [toPhoto])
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
    if (beatId === 'take') { chen.state = 'ride'; startPull() } // he is in the seat already (or gets there under the fade)
    else if (beatId === 'bhag.search' || beatId === 'bhag.wave' || beatId === 'bhag.name') {
      story.bhag.noon = beatId.slice(5) as BhagNoon
      fadeThen(900, () => { chen.state = 'gone'; setCard(true) })
    } else if (beatId === 'bhag.after') fadeThen(1400, () => {
      // the charge room at Louza, at the desk across from Sergeant Rowe (a set of its own; the eye height carries its floor)
      fp.pos.set(CHARGE_STAND.x, 0.12, CHARGE_STAND.z); fp.yaw = 0; fp.pitch = -0.12; fp.eye = CHARGE.floor - 0.12 + CHARGE_STAND.eye
      setBeatId('bhag.statement'); setLine(0)
    }, 'Evening.')
    else if (beatId.startsWith('signed.')) fadeThen(1200, toPhoto) // from the charge room straight to the photograph (no grey street in between)
    else if (beatId === 'lyle.wu') fadeThen(1300, () => {
      chen.state = 'gone'
      // at your desk on the second floor, facing the open window (the eye height carries the floor: FirstPerson keeps your feet on the street)
      fp.pos.set(OFFICE_SEAT.x, 0.12, OFFICE_SEAT.z); fp.yaw = 0; fp.pitch = -0.1; fp.eye = OFFICE.floor - 0.12 + OFFICE_SEAT.eye
      go('office'); setBeatId('lyle.noon'); setLine(0)
    }, 'Noon.')
    else if (beatId === 'lyle.translate' || beatId === 'lyle.keep' || beatId === 'lyle.police') {
      story.lyle.noon = beatId.slice(5) as LyleNoon
      fadeThen(900, () => setCard(true))
    } else if (beatId === 'lyle.boy' || beatId === 'lyle.speak' || beatId === 'lyle.inside') {
      story.lyle.ask = beatId.slice(5) as LyleAsk
      if (!story.lyle.behind && !story.lyle.escort) story.lyle.escort = { s: 0 } // (normally already walking: it starts on the last line)
      relock()
    } else if (beatId === 'lyle.after') fadeThen(1400, () => {
      // back at your desk in the evening, the letter before you (the office again, by lamplight)
      story.lyle.escort = null; story.lyle.behind = true // (the walk out is over; this keeps you seated, the keys held)
      fp.pos.set(OFFICE_SEAT.x, 0.12, OFFICE_SEAT.z); fp.yaw = 0; fp.pitch = -0.22; fp.eye = OFFICE.floor - 0.12 + OFFICE_SEAT.eye
      setBeatId('lyle.letter'); setLine(0)
    }, 'Evening.')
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
    if (beatId === 'after.ask' && next === 'carry') { // under a quick fade you are between your shafts in the road by the pier; he gets up and
      // climbs in behind you, in view (Story turns you to watch him, as in the morning), and once he is in the seat you run
      fadeThen(650, () => {
        fp.pos.set(GATEPOST.x + 1.9, 0, GATEPOST.z + 3.2); fp.yaw = -Math.PI / 2; fp.pitch = -0.03 // south-east of the pier, clear of the pole, facing east
        chen.state = 'board'; story.escape = true
      })
    }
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
    speak(cue.who, cue.text)
    if (cue.sfx === 'chant') chant()
    // its time on screen counts only while the street is running: on the Paused screen it waits with you
    let left = Math.max(5600, voiceSeconds(cue.who, cue.text) * 1000 + 700)
    const id = setInterval(() => {
      if (!story.paused && (fp.locked || params.has('nopause'))) left -= 200
      if (left <= 0) { clearInterval(id); setCue(null); chen.talking = false }
    }, 200)
    return () => clearInterval(id)
  }, [cue])
  // carrying Chen Liang away: the run starts once he is in the seat, and its lines go on by themselves while you run (you
  // ran to the end of the street before; "Someone shouts" waited for a key), then the street greys out
  useEffect(() => {
    if (beatId !== 'after.carry' || escape) return
    const id = setInterval(() => { if (story.escape && chen.state === 'ride') setEscape(true) }, 100)
    return () => clearInterval(id)
  }, [beatId, escape])
  useEffect(() => {
    if (beatId !== 'after.carry' || !escape || !beat) return
    const l = beat.lines[line]
    let left = line === 0 ? 1800 : Math.max(2400, voiceSeconds(l.who, l.text) * 1000 + 800)
    const id = setInterval(() => { if (!story.paused) left -= 100; if (left <= 0) { clearInterval(id); advance() } }, 100) // waits while you are paused
    return () => clearInterval(id)
  }, [beatId, escape, line, beat, advance])
  // (the gate choice used to count down and choose 'stay' for you at 0: a timeout never chooses for the player)
  useEffect(() => { // card: continue with a key
    if (!card) return
    const k = (e: KeyboardEvent) => { if (e.code === 'Space' || e.code === 'Enter' || e.code === 'KeyE') { e.preventDefault(); startAfternoon() } }
    const id = setTimeout(() => window.addEventListener('keydown', k), 600)
    return () => { clearTimeout(id); window.removeEventListener('keydown', k) }
  }, [card, startAfternoon])
  useEffect(() => {
    if (!import.meta.env.DEV) return
    ;(window as unknown as Record<string, unknown>).__story = { story, startPull, startAfternoon, go, end: endDay, choose: (k: string) => choose(k), advance: () => advance(), beat: () => beatId, line: () => line }
  }, [startPull, startAfternoon, go, endDay, choose, advance, beatId, line])

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.repeat || intro) return
      if (e.code === 'KeyV') { setVoicesOff(!voicesOff()); return }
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
      {gl !== 'none' && <GLBoundary>
      <Canvas shadows={lite ? false : 'percentage'} dpr={lite ? 1 : [1, 1.75]} gl={{ antialias: !lite, powerPreference: 'high-performance' }}
        camera={{ fov: 58, near: 0.05, far: 600, position: [fp.pos.x, fp.eye, fp.pos.z] }}
        onCreated={({ gl: r }) => {
          r.domElement.addEventListener('webglcontextlost', () => setGlLost(true))
          r.domElement.addEventListener('webglcontextrestored', () => setGlLost(false))
        }}>
        <Atmosphere />
        <SpeakerFocus />
        <Suspense fallback={null}>
          <World exclude={LOUZA_RANGE} />
          <LouzaSection />
          {AS === 'lyle' && <Office on={stage === 'office' || lyleEvening} evening={lyleEvening} />}
          {AS === 'lyle' && <WuHandbill />}
          {AS === 'bhag' && <ChargeRoom on={bhagEvening} />}
          <TramTracks />
          <TramCar />
          <ChenActor />
          <TalkMarker near={near} who={intro || held ? null : AS === 'lyle' ? (stage === 'stroll' && !metWu.current ? 'wu' : stage === 'afternoon' && roweReady && !story.lyle.met && !story.lyle.behind ? 'rowe' : null) : AS === 'zhou' ? ((stage === 'morning' && (chen.state === 'pace' || chen.state === 'attend')) || (stage === 'afternoon' && (chen.state === 'speak' || chen.state === 'go')) ? 'chen' : null) : cartComing ? 'cart' : null} />
        </Suspense>
        {/* the crowd streams in after the street (its own Suspense so the street never waits for it) */}
        {params.get('people') !== '0' && STREET_LIFE.includes(stage) && <Suspense fallback={null}><Population /></Suspense>}
        <Suspense fallback={null}><Story onEvent={onStory} /></Suspense>
        <FirstPerson paused={held} lockMove={(AS === 'bhag' && ['afternoon', 'gate', 'volley', 'after'].includes(stage)) || (AS === 'lyle' && (stage === 'office' || story.lyle.behind || !!story.lyle.escort))} tether={AS === 'bhag' && stage === 'post' ? BHAG_POST : undefined} run={escape && !photo ? ESCAPE_RUN : undefined} />
        {params.get('debug') !== 'nofx' && !lite && (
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
      </GLBoundary>}
      {gl === 'none' && <GLNotice kind="none" />}
      {glLost && <GLNotice kind="lost" />}

      <div className="walk__reticle" />
      <header className="walk__hud">
        <a href="#/" className="walk__home">Nanking Road, 30 May 1925</a>
        <span>{WHO.name} · {WHO.role}</span>
        <span className="walk__time">{HUD_TIME[stage]}</span>
        <button className="walk__voice" onClick={() => setVoicesOff(!voiceOff)} aria-pressed={!voiceOff}>Voices {voiceOff ? 'off' : 'on'} <kbd>V</kbd></button>
      </header>

      {intro && <Intro part="character" onDone={() => setIntro(false)} who={AS === 'bhag' ? BHAG_INTRO : AS === 'lyle' ? LYLE_INTRO : undefined} />}

      {!intro && !photo && ['morning', 'pull', 'checkpoint', 'post', 'stroll', 'afternoon', 'gate'].includes(stage) && (
        <aside className="walk__obj">
          <p className="walk__objk">What to do</p>
          {stage === 'post' && <>
            <b>Search the rickshaws</b>
            <p>Sergeant Rowe’s order: look under the seat of every rickshaw that comes past. You can step about, but stay at the corner; they come to you.</p>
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
            <p>Pull him east along Nanking Road (<kbd>↑</kbd>). Your passenger, and his bundle, are in the seat behind you.</p>
          </>}
          {stage === 'stroll' && <>
            <b>See Mr. Wu yourself</b>
            <p>Your firm’s biggest dealer, Mr. Wu, has not taken his order. His cloth shop is at the Louza end of Nanking Road, on this side. Walk there and press <kbd>E</kbd>.</p>
          </>}
          {AS === 'lyle' && (stage === 'afternoon' || stage === 'gate') && (story.lyle.behind ? <>
            <b>Behind the line</b>
            <p>You stay where the sergeant put you.</p>
          </> : <>
            <b>Outside Louza Police Station</b>
            <p>Mr. Chen’s brother is the one speaking. The sergeant by the gate knows you: walk up to him (follow the marker).</p>
          </>)}
          {AS === 'zhou' && (stage === 'afternoon' || stage === 'gate') && <>
            <b>Outside Louza Police Station</b>
            <p>Find the student from this morning in the crowd, and stay close to him.</p>
          </>}
        </aside>
      )}

      {!held && !locked && (
        <div className={`walk__intro${entered ? ' is-paused' : ''}`}>
          <b>{entered ? 'Paused' : `You see Nanking Road through ${WHO.name}’s eyes`}</b>
          <span className="walk__click">{entered ? 'Click to go back into the street' : 'Click anywhere to step into the street'}</span>
          {entered && <button className="walk__end" onClick={endDay} title="Go straight to the names of the dead and the records">Skip to the end of the day →</button>}
        </div>
      )}
      {!intro && (
        <aside className={`walk__keys${cur || cue ? ' is-hidden' : ''}`} aria-label="Controls" aria-hidden={!!(cur || cue)}>
          <p className="walk__objk">Controls</p>
          <dl>
            <dt>Mouse</dt><dd>look around</dd>
            <dt>↑ ↓ ← →</dt><dd>walk</dd>
            <dt>Shift</dt><dd>run</dd>
            <dt>E</dt><dd>speak</dd>
            <dt>V</dt><dd>voices on or off</dd>
            <dt>Esc</dt><dd>free the mouse</dd>
          </dl>
        </aside>
      )}
      {!held && locked && (stage === 'morning' || stage === 'stroll' || stage === 'post') && guide !== 'done' && <div className="walk__coach" key={guide}>{COACH[guide]}</div>}

      {onDuty && !held && !near && <div className="walk__prompt">You are on duty at this corner. You cannot leave your post.</div>}
      {near && !held && <div className="walk__prompt"><kbd>E</kbd> {AS === 'lyle' ? 'Speak to Mr. Wu' : 'Speak to him'}</div>}

      {bhagEvening && (
        <div className="walk__evening walk__office" aria-hidden>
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
      {lyleEvening && (
        <div className="walk__evening walk__office" aria-hidden>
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
          {cur.tag === 'fact' && <p className="walk__objk">Historical record</p>}
          {cur.who && <p className="walk__who">{shownWho(cur.who)}</p>}
          <p className={`walk__line${cur.who ? '' : ' is-narr'}`}>{cur.text}</p>
          <div className="walk__meta">{!showChoices && <span>E / click to continue</span>}{beatId === 'gate' && gateLeft > 0 && <span>The crowd is still pushing.</span>}</div>
          {showChoices && (
            <div className="walk__choices">
              {beat!.choices!.map((c) => <button key={c.key} onClick={(e) => { e.stopPropagation(); choose(c.next) }}><kbd>{c.key}</kbd> {c.label}</button>)}
            </div>
          )}
        </div>
      )}
      {!cur && cue && (
        <div className="walk__sub is-cue" aria-live="polite">
          {cue.who && <p className="walk__who">{shownWho(cue.who)}</p>}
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
