import manifest from './voices.json'

/**
 * Spoken lines (scripts/voice_lines.py voices them offline with Kokoro into public/audio/voice/<key>.mp3).
 * A line is voiced only if its key is in voices.json: the speaking characters and the narrator (who ''); the player
 * and Chinese-language lines stay silent.
 * Voices can be switched off (V, or the button in the street's header); the choice is remembered.
 */
const SECONDS = manifest as Record<string, number>
const MUTE_KEY = 'voices-off'
const enc = new TextEncoder()

/** FNV-1a, 32-bit, over UTF-8 of "who|text": the same as key() in scripts/voice_lines.py. */
export function voiceKey(who: string, text: string) {
  let h = 0x811c9dc5
  for (const b of enc.encode(`${who}|${text}`)) h = Math.imul(h ^ b, 0x01000193) >>> 0
  return h.toString(16).padStart(8, '0')
}

/** How long the line takes to say (0 if it has no voice). */
export function voiceSeconds(who: string, text: string) {
  return SECONDS[voiceKey(who, text)] ?? 0
}

let current: HTMLAudioElement | null = null
let off = localStorage.getItem(MUTE_KEY) === '1'
const listeners = new Set<(off: boolean) => void>()

export const voicesOff = () => off
export function setVoicesOff(v: boolean) {
  off = v
  localStorage.setItem(MUTE_KEY, v ? '1' : '0')
  if (v) stopVoice()
  listeners.forEach((f) => f(v))
}
export function onVoicesOff(f: (off: boolean) => void) { listeners.add(f); return () => { listeners.delete(f) } }

/** Say a line, cutting off whatever was being said. Lines without a voice just stop the last one. */
export function speak(who: string, text: string) {
  stopVoice()
  if (off || !voiceSeconds(who, text)) return
  const a = new Audio(`${import.meta.env.BASE_URL}audio/voice/${voiceKey(who, text)}.mp3`)
  a.volume = 0.95
  current = a
  void a.play().catch(() => {}) // before any click the browser may refuse; the text is still there
}

/** Esc: the line being said waits where it is, and goes on when you come back. */
export function holdVoice(on: boolean) {
  if (!current) return
  if (on) current.pause()
  else if (!current.ended) void current.play().catch(() => {})
}

export function stopVoice() {
  if (current) { current.pause(); current = null }
}
