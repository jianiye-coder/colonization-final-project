// Screenshots of the Louza stretch and the 1925 photo-match frames (dev server + Chrome for Testing).
//
//   PLAYWRIGHT_CORE=/path/to/node_modules/playwright-core/index.mjs \
//   node scripts/louza_shots.mjs <out_dir> [port=5173] [extra query]
//
// Writes eye-level views (morning, with people), the two photo-match frames (the photos' light, Chinese signs,
// no people) with the control points projected through the live three.js camera (<name>-proj.json, for
// blender/photo_compare.py), and draw-call / triangle counts. Dev only: it patches the served WalkPage
// module so the harness also exposes `nav` and the R3F store (the repo's WalkPage stays as it is).
import fs from 'fs'
import path from 'path'

const [out = 'docs/screens/v2/louza-v3/ingame', port = '5173', extra = ''] = process.argv.slice(2)
fs.mkdirSync(out, { recursive: true })
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..')
const FIT = `${ROOT}/docs/screens/v2/louza-v2/blender`
const { chromium } = await import(process.env.PLAYWRIGHT_CORE || 'playwright-core')
const exe = process.env.CHROME || `${process.env.HOME}/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing`
const browser = await chromium.launch({ executablePath: exe, headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const base = `http://localhost:${port}`

async function open(query) {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1200 } })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)) })
  await page.route(/\/src\/walk\/WalkPage\.tsx(\?.*)?$/, async (route) => {
    const r = await route.fetch()
    const body = (await r.text()).replace(/keys: nav\.keys(\s*)\}/, 'keys: nav.keys, nav, three: get$1}')
    await route.fulfill({ response: r, body })
  })
  await page.goto(`${base}/?t=${Date.now()}&intro=0&nopause=1${query}${extra}#/walk`)
  await page.waitForFunction(() => typeof window.__walk === 'object', null, { timeout: 120000 })
  await page.waitForTimeout(8000)
  await page.addStyleTag({ content: '[class^="walk__"]:not(.walk):not(canvas), .guide, .coach { display: none !important }' })
  return { page, errors }
}

const ev = (page, s) => page.evaluate(s)
async function shot(page, name, x, z, yaw, pitch = 0, eye = 1.62, tramX = 40) {
  await ev(page, `window.__walk.fp.eye = ${eye}; window.__walk.nav.tramX = ${tramX}; window.__walk.goto(${x}, ${z}, ${yaw}); window.__walk.look(${yaw}, ${pitch}); window.__walk.step(0.4)`)
  await page.screenshot({ path: `${out}/${name}.png` })
}
async function project(page, name) {
  const cw = JSON.parse(fs.readFileSync(`${FIT}/control_world.json`))
  const proj = await page.evaluate((cw) => {
    const cam = window.__walk.three().camera
    cam.updateMatrixWorld()
    const res = { fov: cam.fov, aspect: cam.aspect, pos: cam.position.toArray(), pts: {} }
    for (const [k, [x, y, z]] of Object.entries(cw)) {
      const v = cam.position.clone().set(x, z, -y).project(cam)
      res.pts[k] = [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight, v.z]
    }
    return res
  }, cw)
  fs.writeFileSync(`${out}/${name}-proj.json`, JSON.stringify(proj, null, 1))
}
const calls = (page) => ev(page, 'JSON.stringify(window.__walk.drawCalls(15))')

// 1) the photo-match frames: the photographs' own light (?sun=photo), the period Chinese signs, an empty street
const pm = await open('&sun=photo&signs=zh&people=0')
for (const [name, file] of [['photo-pose', 'photo_fit.json'], ['bnf-pose', 'photo_fit_bnf.json']]) {
  if (!fs.existsSync(`${FIT}/${file}`)) continue
  const f = JSON.parse(fs.readFileSync(`${FIT}/${file}`))
  await shot(pm.page, name, f.pos[0], -f.pos[1], -f.bearing, f.pitch, f.pos[2])
  await project(pm.page, name)
}
const streetOnly = await calls(pm.page)
await pm.page.close()

// 2) eye-level views of the stretch, morning, with the street's people
const v = await open('')
const VIEWS = [['a-start', 11, 4.6, 90], ['b-gate', -17.5, 4.2, 0, 10], ['c-corner-se', -26, 6.5, -46.6, 6], ['d-northpave', 22, -6.6, 90, 2],
  ['e-southpave', -10, 6.8, -90, 2], ['f-corner', -6, -6.4, 100, 8], ['g-east', 26, 3.0, 95, 3], ['h-dongchong', -2, 3.2, -10, 14]]
for (const [n, x, z, yaw, pitch = 0] of VIEWS) await shot(v.page, n, x, z, yaw, pitch)
await shot(v.page, 'i-tram', -16, 6.4, -62, 4, 1.62, -9)
await ev(v.page, 'window.__walk.fp.eye = 1.62; window.__walk.goto(-20, 6.2, -40); window.__walk.look(-40, 6)')
const busiest = await calls(v.page)
console.log(JSON.stringify({ streetOnly, busiest, errors: [...pm.errors, ...v.errors] }))
await browser.close()
