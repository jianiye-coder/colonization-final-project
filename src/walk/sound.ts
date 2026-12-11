/**
 * The afternoon's sound, synthesised (no recordings): the crowd's murmur, its silence, and the volley.
 * The shooting is heard, not shown (design v2, "the shooting, with restraint").
 */
let ctx: AudioContext | null = null
let held = false // Esc in the street: everything already sounding or scheduled (a volley, the chant) waits with the story
let master: GainNode | null = null
let crowd: { gain: GainNode; src: AudioBufferSourceNode } | null = null

function ac() {
  if (!ctx) {
    ctx = new AudioContext()
    master = ctx.createGain()
    master.gain.value = 0.9
    master.connect(ctx.destination)
  }
  if (ctx.state === 'suspended' && !held) void ctx.resume()
  master!.gain.cancelScheduledValues(ctx.currentTime)
  master!.gain.setValueAtTime(0.9, ctx.currentTime)
  return ctx
}

/** Pause or resume all of the street's sound where it is (Esc: the story pauses, and so does what you hear). */
export function holdSound(on: boolean) {
  held = on
  if (!ctx) return
  void (on ? ctx.suspend() : ctx.resume())
}

/** Call from a click or key press (Safari only lets audio start inside a user gesture). */
export function unlockAudio() { ac() }

const live: AudioNode[] = [] // volleys still ringing, cut off if you leave

function noise(seconds: number, brown = false) {
  const c = ac()
  const b = c.createBuffer(1, Math.floor(c.sampleRate * seconds), c.sampleRate)
  const d = b.getChannelData(0)
  let last = 0
  for (let i = 0; i < d.length; i++) {
    const w = Math.random() * 2 - 1
    if (brown) { last = (last + 0.02 * w) / 1.02; d[i] = last * 3.5 } else d[i] = w
  }
  return b
}

/** A crowd: brown noise through a voice-band filter, its level breathing slowly. level 0…1. */
export function murmur(level: number, fade = 1.5) {
  const c = ac()
  if (!crowd) {
    const src = c.createBufferSource()
    src.buffer = noise(6, true)
    src.loop = true
    const bp = c.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 520; bp.Q.value = 0.6
    const bp2 = c.createBiquadFilter(); bp2.type = 'peaking'; bp2.frequency.value = 1400; bp2.gain.value = 5
    const lfo = c.createOscillator(); lfo.frequency.value = 0.13
    const lfoGain = c.createGain(); lfoGain.gain.value = 0.25
    const gain = c.createGain(); gain.gain.value = 0
    const swell = c.createGain(); swell.gain.value = 1
    lfo.connect(lfoGain).connect(swell.gain)
    src.connect(bp).connect(bp2).connect(swell).connect(gain).connect(master!)
    src.start(); lfo.start()
    crowd = { gain, src }
  }
  const g = crowd.gain.gain
  g.cancelScheduledValues(c.currentTime)
  g.setValueAtTime(g.value, c.currentTime)
  g.linearRampToValueAtTime(level * 0.55, c.currentTime + Math.max(0.05, fade))
}

/** Rifle fire, a ragged volley over ~seconds: sharp crack, low thump, a short echo off the façades. */
export function volley({ shots = 44, spread = 10, distant = false } = {}) {
  const seconds = spread // how the shots are spread out; the real duration is not known
  const c = ac()
  const out = c.createGain()
  out.gain.value = distant ? 0.32 : 1
  const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = distant ? 650 : 9000
  const echo = c.createDelay(1); echo.delayTime.value = 0.21
  const fb = c.createGain(); fb.gain.value = 0.32
  const eLp = c.createBiquadFilter(); eLp.type = 'lowpass'; eLp.frequency.value = 1800
  out.connect(lp).connect(master!)
  lp.connect(echo).connect(eLp).connect(fb).connect(echo)
  eLp.connect(master!)
  const burst = noise(0.3)
  // first a near-volley, then ragged single shots tailing off
  const times: number[] = []
  for (let i = 0; i < shots; i++) {
    const u = i / shots
    times.push(u < 0.35 ? u * 0.35 * seconds + Math.random() * 0.25 : 0.12 * seconds + Math.pow(u, 1.6) * 0.88 * seconds + Math.random() * 0.4)
  }
  const t0 = c.currentTime + 0.05
  for (const t of times) {
    const s = c.createBufferSource(); s.buffer = burst
    const hp = c.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 350 + Math.random() * 300
    const g = c.createGain()
    const at = t0 + t, peak = 0.5 + Math.random() * 0.5
    g.gain.setValueAtTime(0, at)
    g.gain.linearRampToValueAtTime(peak, at + 0.002)
    g.gain.exponentialRampToValueAtTime(0.001, at + 0.16 + Math.random() * 0.08)
    s.connect(hp).connect(g).connect(out)
    s.start(at); s.stop(at + 0.3)
    const o = c.createOscillator(); o.frequency.setValueAtTime(95, at); o.frequency.exponentialRampToValueAtTime(40, at + 0.12)
    const og = c.createGain(); og.gain.setValueAtTime(0.6 * peak, at); og.gain.exponentialRampToValueAtTime(0.001, at + 0.18)
    o.connect(og).connect(out)
    o.start(at); o.stop(at + 0.2)
  }
  live.push(out, echo)
  setTimeout(() => { for (const n of [out, echo, fb, eLp, lp]) n.disconnect(); live.splice(live.indexOf(out), 2) }, (seconds + 3) * 1000)
  return times.map((t) => t + 0.05)
}

/** The crowd's slogan, 打倒帝国主义 / 收回租界 twice (public/audio/sfx/chant-zh.mp3: macOS Mandarin voices layered at
 * different pitches and offsets). Not a voice line: it plays with voices off too, as the murmur and the volley do. */
let chantBuf: Promise<AudioBuffer> | null = null
export function chant(level = 0.85) {
  const c = ac()
  chantBuf ??= fetch(`${import.meta.env.BASE_URL}audio/sfx/chant-zh.mp3`).then((r) => r.arrayBuffer()).then((b) => c.decodeAudioData(b))
  void chantBuf.then((buf) => {
    const src = c.createBufferSource(), g = c.createGain()
    src.buffer = buf; g.gain.value = level
    src.connect(g).connect(master!)
    live.push(g)
    src.start()
    src.onended = () => { g.disconnect(); const i = live.indexOf(g); if (i >= 0) live.splice(i, 1) }
  }).catch(() => { chantBuf = null })
}

/** Leaving the street: everything stops, including shots already scheduled. */
export function stopAll() {
  if (!ctx) return
  if (crowd) { crowd.gain.gain.cancelScheduledValues(ctx.currentTime); crowd.gain.gain.setValueAtTime(0, ctx.currentTime) }
  for (const n of live.splice(0)) n.disconnect()
  master!.gain.cancelScheduledValues(ctx.currentTime)
  master!.gain.setValueAtTime(0, ctx.currentTime)
  void ctx.suspend()
}
