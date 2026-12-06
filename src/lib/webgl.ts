/**
 * Can this browser draw the street? three.js (r163+) needs WebGL 2; without it the renderer throws and, with nothing
 * to catch it, React empties the whole page (a friend's machine: the "You are …" page flashed, then a blank page).
 *
 *  'ok'   WebGL 2 on a real graphics card
 *  'lite' WebGL 2 only in software or on a weak/blocklisted GPU (Chrome's failIfMajorPerformanceCaveat, SwiftShader,
 *         llvmpipe, Microsoft Basic Render): the street is drawn without shadows, the post effects or the retina pixels
 *  'none' no WebGL 2 at all: a notice instead of the street
 *
 * ?lite=1 forces the light street, ?lite=0 refuses it. Checked once, on the first call.
 */
export type GLSupport = 'ok' | 'lite' | 'none'

const SOFTWARE = /swiftshader|llvmpipe|softpipe|software|basic render|microsoft basic/i

function probe(strict: boolean): { gl: WebGL2RenderingContext; renderer: string } | null {
  try {
    const gl = document.createElement('canvas').getContext('webgl2', strict ? { failIfMajorPerformanceCaveat: true } : undefined)
    if (!gl) return null
    const info = gl.getExtension('WEBGL_debug_renderer_info')
    const renderer = String((info && gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) || gl.getParameter(gl.RENDERER) || '')
    return { gl, renderer }
  } catch {
    return null
  }
}

/** Free the test context straight away (browsers allow only a handful at once). */
const release = (gl: WebGL2RenderingContext) => gl.getExtension('WEBGL_lose_context')?.loseContext()

let cached: GLSupport | null = null

export function glSupport(): GLSupport {
  if (cached) return cached
  const force = new URLSearchParams(location.search).get('lite')
  const strict = probe(true)
  if (strict) {
    release(strict.gl)
    cached = force === '1' || (force !== '0' && SOFTWARE.test(strict.renderer)) ? 'lite' : 'ok'
    return cached
  }
  const loose = probe(false)
  if (loose) { release(loose.gl); cached = force === '0' ? 'ok' : 'lite'; return cached }
  cached = 'none'
  return cached
}

/** The same page in the light street (keeps ?as=…). */
export function liteHref(): string {
  const p = new URLSearchParams(location.search)
  p.set('lite', '1')
  return `${location.pathname}?${p}${location.hash}`
}
