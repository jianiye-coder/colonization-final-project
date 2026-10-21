import { useEffect } from 'react'
import { useThree } from '@react-three/fiber'
import { Raycaster, Vector3, type Material, type Mesh, type Object3D } from 'three'
import { nav, TRAM } from '../lib/nav'
import { useGame } from '../lib/store'
import { resetLife } from './Life'
import { crowdMetrics } from './Crowd'
import { SIGN_RECTS } from './World'
import { CAM, LOOK_AHEAD } from './Player'

/**
 * Dev-only harness (web-3d-project playbook): deterministic time and numbers, because
 * headless Chromium renders at ~2 fps and you can't judge motion by eye.
 *   __ws.pose('M'|'A'|'G')   fixed measurement poses (resets the seeded world first)
 *   __ws.step(s)             advance the frame loop at a fixed dt
 *   __ws.drawCalls(n)        average calls/triangles per frame, all passes
 *   __ws.callsBy(n)          the same, split by scene part × pass (main / shadow / post)
 *   __ws.frameCheck(id)      is a sign fully inside the UI-free safe rect?
 *   __ws.occlusion()         share of 5 camera→player rays blocked by opaque geometry
 *   __ws.tramSim()           60 s seeded tram/player scripts → overlap + occlusion stats
 *   __ws.crowd()             staging metrics for the Louza crowd
 */
export const POSES = { M: { phase: 'morning', x: 4, z: 2 }, A: { phase: 'afternoon', x: -20, z: 4 }, G: { phase: 'afternoon', x: -28, z: 4.5 } } as const

export default function Harness() {
  const get = useThree((s) => s.get)
  useEffect(() => {
    if (!import.meta.env.DEV) return
    const step = (seconds: number, dt = 1 / 30) => {
      const s = get()
      s.setFrameloop('never')
      let t = s.clock.elapsedTime
      const n = Math.max(1, Math.round(seconds / dt))
      for (let i = 0; i < n; i++) { t += dt; s.advance(t) }
      s.setFrameloop('always')
      return { x: +nav.player.x.toFixed(2), z: +nav.player.z.toFixed(2) }
    }
    const snapCam = () => {
      const cam = get().camera
      cam.position.copy(nav.player).add(CAM)
      cam.lookAt(cam.position.x, 0, cam.position.z - CAM.z - LOOK_AHEAD)
    }
    const goto = (x: number, z: number) => { nav.player.set(x, 0, z); nav.target = null; snapCam(); return step(0.3) }
    const reset = () => { resetLife(); const s = get(); s.clock.elapsedTime = 0; s.clock.oldTime = performance.now() }
    const pose = (id: keyof typeof POSES) => {
      const p = POSES[id]
      const st = useGame.getState()
      st.close(); st.setPhase(p.phase)
      reset()
      return goto(p.x, p.z)
    }
    const drawCalls = (frames = 30) => {
      const info = get().gl.info
      step(0.2)
      info.autoReset = false
      info.reset()
      step(frames / 30)
      const r = { calls: Math.round(info.render.calls / frames), triangles: Math.round(info.render.triangles / frames), geometries: info.memory.geometries, textures: info.memory.textures }
      info.autoReset = true
      return r
    }
    const partOf = (o: Object3D | null) => { while (o) { if (o.userData?.part) return o.userData.part as string; o = o.parent } return 'other' }
    const callsBy = (frames = 10) => {
      const gl = get().gl as unknown as { renderBufferDirect: (...a: unknown[]) => void }
      const orig = gl.renderBufferDirect
      const counts: Record<string, number> = {}
      gl.renderBufferDirect = function (this: unknown, ...a: unknown[]) {
        const mat = a[3] as Material & { isMeshDepthMaterial?: boolean; isMeshDistanceMaterial?: boolean }
        const obj = a[4] as Object3D
        const pass = mat.isMeshDepthMaterial || mat.isMeshDistanceMaterial ? 'shadow' : obj.parent ? 'main' : 'post'
        const k = `${partOf(obj)}:${pass}`
        counts[k] = (counts[k] ?? 0) + 1
        return orig.apply(this, a)
      }
      step(frames / 30)
      gl.renderBufferDirect = orig
      const out: Record<string, number> = {}
      let total = 0
      for (const [k, v] of Object.entries(counts).sort((x, y) => y[1] - x[1])) { out[k] = +(v / frames).toFixed(1); total += v / frames }
      return { total: Math.round(total), ...out }
    }
    const safeRect = () => {
      const r = get().gl.domElement.getBoundingClientRect()
      const hud = document.querySelector('.hud__top')?.getBoundingClientRect()
      const keys = document.querySelector('.hud__keys')?.getBoundingClientRect()
      return { left: r.left, right: r.right, top: Math.max(r.top, hud?.bottom ?? 0), bottom: Math.min(r.bottom, keys?.top ?? r.bottom) }
    }
    const frameCheck = (id = 'louza') => {
      const s = SIGN_RECTS.find((q) => q.id === id)
      if (!s) return { error: `no sign ${id}` }
      const cam = get().camera, r = get().gl.domElement.getBoundingClientRect()
      const pts = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => {
        const v = new Vector3(s.x + (sx * s.w) / 2, s.y + (sy * s.h) / 2, s.z).project(cam)
        return { x: r.left + ((v.x + 1) / 2) * r.width, y: r.top + ((1 - v.y) / 2) * r.height }
      })
      const box = { left: Math.min(...pts.map((p) => p.x)), right: Math.max(...pts.map((p) => p.x)), top: Math.min(...pts.map((p) => p.y)), bottom: Math.max(...pts.map((p) => p.y)) }
      const safe = safeRect()
      const pass = box.left >= safe.left && box.right <= safe.right && box.top >= safe.top && box.bottom <= safe.bottom
      return { id, pass, box: Object.fromEntries(Object.entries(box).map(([k, v]) => [k, Math.round(v)])), safe: Object.fromEntries(Object.entries(safe).map(([k, v]) => [k, Math.round(v)])) }
    }
    const ray = new Raycaster()
    const blockers: Record<string, number> = {}
    const occlusion = () => {
      const { camera, scene } = get()
      const p = nav.player
      let blocked = 0
      const ys = [0.25, 0.6, 0.95, 1.3, 1.65]
      for (const y of ys) {
        const target = new Vector3(p.x, y, p.z)
        const dir = target.clone().sub(camera.position)
        const dist = dir.length()
        ray.set(camera.position, dir.normalize())
        const hits = ray.intersectObjects(scene.children, true).filter((h) => {
          const part = partOf(h.object)
          if (part === 'player' || part === 'ground') return false
          const m = (h.object as Mesh).material as Material & { opacity?: number }
          return !(m && m.transparent && (m.opacity ?? 1) < 0.6) && h.object.visible
        })
        if (hits.length && hits[0].distance < dist - 0.3) { blocked++; const k = partOf(hits[0].object); blockers[k] = (blockers[k] ?? 0) + 1 }
      }
      return blocked / ys.length
    }
    /** Three tram scripts × 20 s each: stand on the track, cross in front, stand just north of it. */
    const tramSim = () => {
      const st = useGame.getState()
      st.close(); st.setPhase('morning')
      const scripts = [
        { name: 'stand-on-track', start: [6, 1.7], move: [0, 0] },
        { name: 'cross-in-front', start: [-12, 6.5], move: [0, -1] },
        { name: 'north-of-tram', start: [-4, 0.0], move: [0, 0] },
      ]
      const rows = scripts.map((sc) => {
        reset(); nav.tramX = sc.name === 'cross-in-front' ? -26 : -22
        nav.player.set(sc.start[0], 0, sc.start[1]); snapCam()
        let overlap = 0, worstOcc = 0, frames = 0, over20 = 0
        for (const k in blockers) delete blockers[k]
        for (let f = 0; f < 600; f++) {
          if (sc.move[1]) { nav.player.z += sc.move[1] * (1 / 30) * 1.2; if (nav.player.z < -6) nav.player.z = 6.5 }
          step(1 / 30)
          const inside = Math.abs(nav.player.x - nav.tramX) < TRAM.half && Math.abs(nav.player.z - TRAM.z) < TRAM.width
          if (inside) overlap++
          if (f % 5 === 0) { const o = occlusion(); worstOcc = Math.max(worstOcc, o); if (o > 0.2) over20++; frames++ }
        }
        return { script: sc.name, overlapFrames: overlap, worstOcclusion: worstOcc, samplesOver20: over20, sampled: frames, blockers: { ...blockers }, tramX: +nav.tramX.toFixed(1) }
      })
      return rows
    }
    const press = (code: string, seconds: number) => { nav.keys.add(code); const r = step(seconds); nav.keys.delete(code); return r }
    ;(window as unknown as Record<string, unknown>).__ws = { three: get, nav, game: useGame, step, goto, pose, reset, drawCalls, callsBy, frameCheck, occlusion, tramSim, crowd: crowdMetrics, press }
    return () => { delete (window as unknown as Record<string, unknown>).__ws }
  }, [get])
  return null
}
