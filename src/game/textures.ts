import { CanvasTexture, SRGBColorSpace } from 'three'
import { rng } from '../lib/rand'

/** Plain wall-colour strip at the top of every building texture: all non-front faces sample it, so a building is ONE draw call. */
export const BAND = 16

const cache = new Map<string, CanvasTexture>()

function tex(key: string, w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) {
  const hit = cache.get(key)
  if (hit) return hit
  const c = document.createElement('canvas')
  c.width = w; c.height = h
  draw(c.getContext('2d')!)
  const t = new CanvasTexture(c)
  t.colorSpace = SRGBColorSpace
  t.anisotropy = 4
  cache.set(key, t)
  return t
}

export type FacadeSpec = { wall: string; floors: number; bays: number; style: 'shop' | 'stone' | 'store' | 'police' | 'hong'; seed: number }

/** Front façade: wall, window grid, ground-floor shopfront. Drawn once per spec. */
export function facade(s: FacadeSpec) {
  const W = 256 * Math.max(1, s.bays / 3), H = 128 * s.floors
  return tex(`f:${JSON.stringify(s)}`, W, H + BAND, (g) => {
    g.fillStyle = s.wall; g.fillRect(0, 0, W, H + BAND)
    g.translate(0, BAND)
    // grime + weathering (seeded, so frames and screenshots are reproducible)
    const r = rng(s.seed + 7)
    for (let i = 0; i < 400; i++) {
      g.fillStyle = `rgba(40,30,20,${r.next() * 0.05})`
      g.fillRect(r.next() * W, r.next() * H, 2 + r.next() * 10, 2 + r.next() * 18)
    }
    const fh = H / s.floors, bw = W / s.bays
    for (let f = 0; f < s.floors; f++) {
      // string course between floors
      g.fillStyle = 'rgba(30,22,15,0.25)'; g.fillRect(0, f * fh, W, 4)
      for (let b = 0; b < s.bays; b++) {
        const x = b * bw, y = f * fh
        if (f === s.floors - 1) {
          // ground floor
          if (s.style === 'police' && b === Math.floor(s.bays / 2)) {
            g.fillStyle = '#1d1a17'; g.beginPath(); g.moveTo(x + bw * 0.15, y + fh); g.lineTo(x + bw * 0.15, y + fh * 0.35)
            g.arc(x + bw / 2, y + fh * 0.35, bw * 0.35, Math.PI, 0); g.lineTo(x + bw * 0.85, y + fh); g.fill()
            continue
          }
          g.fillStyle = s.style === 'shop' ? '#2a2420' : '#241f1b'
          g.fillRect(x + bw * 0.08, y + fh * 0.18, bw * 0.84, fh * 0.82)
          g.fillStyle = 'rgba(255,214,150,0.35)'
          g.fillRect(x + bw * 0.12, y + fh * 0.24, bw * 0.76, fh * 0.45)
          continue
        }
        const arched = s.style === 'stone' || s.style === 'hong' || s.style === 'police'
        g.fillStyle = '#2b2622'
        const wx = x + bw * 0.28, wy = y + fh * 0.22, ww = bw * 0.44, wh = fh * 0.58
        g.fillRect(wx, wy + (arched ? ww / 2 : 0), ww, wh - (arched ? ww / 2 : 0))
        if (arched) { g.beginPath(); g.arc(wx + ww / 2, wy + ww / 2, ww / 2, Math.PI, 0); g.fill() }
        g.fillStyle = 'rgba(190,170,130,0.5)'; g.fillRect(wx + ww / 2 - 1, wy, 2, wh)
        g.fillStyle = 'rgba(255,255,255,0.12)'; g.fillRect(wx - 4, wy + wh, ww + 8, 5)
      }
    }
    if (s.style === 'hong' || s.style === 'store') {
      g.fillStyle = 'rgba(250,240,220,0.35)'
      for (let b = 0; b <= s.bays; b++) g.fillRect(b * bw - 5, fh, 10, H - fh * 1.0)
    }
  })
}

const SERIF = 'Georgia, "Times New Roman", serif'
const MONO = '"IBM Plex Mono", ui-monospace, monospace'

/** Lacquered signboard sized to its text. */
export function sign(text: string, opts: { bg?: string; fg?: string; sub?: string } = {}) {
  const { bg = '#1f1a16', fg = '#e9c46a', sub } = opts
  const m = document.createElement('canvas').getContext('2d')!
  m.font = `700 72px ${SERIF}`; const tw = m.measureText(text).width
  m.font = `600 26px ${MONO}`; const sw = sub ? m.measureText(sub).width : 0
  const W = Math.ceil(Math.max(tw, sw) + 90), H = sub ? 168 : 116
  return tex(`s:${text}:${bg}:${fg}:${sub}`, W, H, (g) => {
    g.fillStyle = bg; g.fillRect(0, 0, W, H)
    g.strokeStyle = fg; g.lineWidth = 4; g.strokeRect(10, 10, W - 20, H - 20)
    g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle'
    g.font = `700 72px ${SERIF}`; g.fillText(text, W / 2, sub ? 70 : H / 2 + 3)
    if (sub) { g.font = `600 26px ${MONO}`; g.fillText(sub, W / 2, 132) }
  })
}

export const signAspect = (t: CanvasTexture) => {
  const c = t.image as HTMLCanvasElement
  return c.width / c.height
}

/** Cut-away section seen from above (the diorama's removed "fourth wall"): a hatched,
 *  darker roof so it never outshines the street, with a small name plaque on the street edge. */
export function section(name: string, wall: string, wUnits: number, dUnits: number) {
  const PX = 48, W = Math.round(wUnits * PX), H = Math.round(dUnits * PX)
  return tex(`sec:${name}:${wall}:${W}:${H}`, W, H + BAND, (g) => {
    g.fillStyle = wall; g.fillRect(0, 0, W, BAND)
    g.translate(0, BAND)
    g.fillStyle = '#9f9272'; g.fillRect(0, 0, W, H)
    g.strokeStyle = 'rgba(60,48,32,0.35)'; g.lineWidth = 2
    for (let x = -H; x < W; x += 14) { g.beginPath(); g.moveTo(x, H); g.lineTo(x + H, 0); g.stroke() }
    g.strokeStyle = 'rgba(35,27,19,0.55)'; g.lineWidth = 4; g.strokeRect(2, 2, W - 4, H - 4)
    if (name) {
      g.font = `700 26px ${SERIF}`
      const tw = g.measureText(name).width + 28
      g.fillStyle = '#efe4c8'; g.fillRect(W / 2 - tw / 2, 12, tw, 38)
      g.strokeStyle = '#231b13'; g.lineWidth = 2; g.strokeRect(W / 2 - tw / 2, 12, tw, 38)
      g.fillStyle = '#231b13'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(name, W / 2, 32)
    }
  })
}
