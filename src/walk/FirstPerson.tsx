import { useEffect } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Euler, Vector3 } from 'three'
import { nav, TRAM } from '../lib/nav'
import { STREET, chen, crowd, fp, groundY } from './scene'
import { POLES } from './LouzaSection'
import { story } from './day'

const WALK = 2.1, HURRY = 3.8 // a little brisker than life: the street is compressed, and a slow walk feels like wading
const reduced = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches
const e = new Euler(0, 0, 0, 'YXZ'), f = new Vector3(), r = new Vector3()
let stepPhase = 0

/**
 * First-person walking (design v2 §2): click to lock the pointer, mouse to look (pitch ±75°),
 * Arrow keys to walk at 2.1 m/s (WASD also works, unadvertised), Shift to run. Head-bob 2 cm, stepping with your speed (off with reduced motion).
 */
/** lockMove: you can look but not walk (Bhag Singh's place in the rifle line). tether: walk, but only within r of a point (his post).
 * run: you run on your own, along (x, z) at `speed` m/s, whatever the keys and even under a line of text (Zhou pulling Chen Liang away). */
const NOPAUSE = typeof location !== 'undefined' && new URLSearchParams(location.search).has('nopause') // dev: move without the pointer lock

export default function FirstPerson({ paused, lockMove = false, tether, run }: { paused: boolean; lockMove?: boolean; tether?: { x: number; z: number; r: number }; run?: { x: number; z: number; speed: number } }) {
  const { camera, gl } = useThree()

  useEffect(() => {
    const el = gl.domElement
    const click = () => { if (!paused) el.requestPointerLock?.() }
    const lockChange = () => { fp.locked = document.pointerLockElement === el }
    const move = (ev: MouseEvent) => {
      if (!fp.locked) return
      fp.yaw -= ev.movementX * 0.0022
      fp.pitch = Math.max(-1.3, Math.min(1.3, fp.pitch - ev.movementY * 0.0022))
    }
    const down = (ev: KeyboardEvent) => { if (/^(Key[WASD]|Arrow|Shift)/.test(ev.code)) { nav.keys.add(ev.code); ev.preventDefault() } }
    const up = (ev: KeyboardEvent) => nav.keys.delete(ev.code)
    const blur = () => nav.keys.clear()
    el.addEventListener('click', click)
    document.addEventListener('pointerlockchange', lockChange)
    document.addEventListener('mousemove', move)
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    window.addEventListener('blur', blur)
    return () => {
      el.removeEventListener('click', click)
      document.removeEventListener('pointerlockchange', lockChange)
      document.removeEventListener('mousemove', move)
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
      window.removeEventListener('blur', blur)
    }
  }, [gl, paused])

  useEffect(() => { if (paused && document.pointerLockElement) document.exitPointerLock() }, [paused])

  useFrame((_, rawDt) => {
    const dt = Math.min(rawDt, 0.05)
    const k = nav.keys
    let mx = 0, mz = 0
    // keys move you only while you are in the street (pointer locked): on the Paused screen the arrows do nothing
    if (!paused && (fp.locked || NOPAUSE) && !lockMove && !(story.as === 'lyle' && (story.lyle.escort || story.lyle.behind))) {
      if (k.has('KeyW') || k.has('ArrowUp')) mz += 1
      if (k.has('KeyS') || k.has('ArrowDown')) mz -= 1
      if (k.has('KeyA') || k.has('ArrowLeft')) mx -= 1
      if (k.has('KeyD') || k.has('ArrowRight')) mx += 1
    }
    const len = run ? 0 : Math.hypot(mx, mz)
    const speed = run ? (story.paused ? 0 : run.speed) : len ? (k.has('ShiftLeft') || k.has('ShiftRight') ? HURRY : WALK) : 0
    fp.moving += (speed - fp.moving) * Math.min(1, dt * (run ? 2.5 : 10)) // a run picks up over a second or so
    if (run) {
      const rl = Math.hypot(run.x, run.z) || 1
      fp.pos.x += (run.x / rl) * fp.moving * dt; fp.pos.z += (run.z / rl) * fp.moving * dt
    } else if (len) {
      f.set(-Math.sin(fp.yaw), 0, -Math.cos(fp.yaw))
      r.set(Math.cos(fp.yaw), 0, -Math.sin(fp.yaw))
      fp.pos.addScaledVector(f, (mz / len) * fp.moving * dt).addScaledVector(r, (mx / len) * fp.moving * dt)
    }
    // Lyle walked in by the sergeant, and then behind the line: read every frame (the prop only follows React renders)
    const held = lockMove || (story.as === 'lyle' && (!!story.lyle.escort || story.lyle.behind)) || (story.as === 'bhag' && !!story.bhag.lift)
    if (held) { if (!story.lyle.escort) fp.moving = 0 } else {
    // the street's edges, the tram, and Chen Liang are solid
    fp.pos.x = Math.max(-STREET.x, Math.min(STREET.x, fp.pos.x))
    fp.pos.z = Math.max(STREET.zMin, Math.min(STREET.zMax, fp.pos.z))
    if (tether) {
      const tx = fp.pos.x - tether.x, tz = fp.pos.z - tether.z, td = Math.hypot(tx, tz)
      if (td > tether.r) { fp.pos.x = tether.x + (tx / td) * tether.r; fp.pos.z = tether.z + (tz / td) * tether.r; if (len) story.tetherAt = performance.now() } // (only while you are trying to walk on)
    }
    const ox = TRAM.half + 0.35 - Math.abs(fp.pos.x - nav.tramX), oz = TRAM.width + 0.35 - Math.abs(fp.pos.z - TRAM.z)
    if (ox > 0 && oz > 0) { if (ox < oz) fp.pos.x += Math.sign(fp.pos.x - nav.tramX || 1) * ox; else fp.pos.z += Math.sign(fp.pos.z - TRAM.z || 1) * oz }
    const dx = fp.pos.x - chen.pos.x, dz = fp.pos.z - chen.pos.z, d = Math.hypot(dx, dz)
    if (chen.state !== 'ride' && chen.state !== 'board' && d < 0.75 && d > 1e-4) { fp.pos.x = chen.pos.x + (dx / d) * 0.75; fp.pos.z = chen.pos.z + (dz / d) * 0.75 }
    for (const [px, pz] of POLES) { // telegraph poles are solid
      const ex = fp.pos.x - px, ez = fp.pos.z - pz, ed = Math.hypot(ex, ez)
      if (ed < 0.42 && ed > 1e-4) { fp.pos.x = px + (ex / ed) * 0.42; fp.pos.z = pz + (ez / ed) * 0.42 }
    }
    // the street's people (Population): pedestrians, Old Xu's load, sentries; rickshaws as oriented boxes
    for (const list of [crowd.circles, story.solids]) for (const c of list) {
      const ex = fp.pos.x - c.x, ez = fp.pos.z - c.z, ed = Math.hypot(ex, ez), R = c.r + 0.3
      if (ed < R && ed > 1e-4) { fp.pos.x = c.x + (ex / ed) * R; fp.pos.z = c.z + (ez / ed) * R }
    }
    for (const b of crowd.boxes) {
      const sn = Math.sin(b.yaw), cs = Math.cos(b.yaw) // forward = (sn, cs), right = (cs, -sn)
      const ex = fp.pos.x - b.x, ez = fp.pos.z - b.z
      const lf = ex * sn + ez * cs, lr = ex * cs - ez * sn
      const pf = Math.min(lf + b.back + 0.3, b.front + 0.3 - lf), pr = b.hx + 0.3 - Math.abs(lr)
      if (pf > 0 && pr > 0) {
        if (pr < pf) { const s = Math.sign(lr || 1) * pr; fp.pos.x += cs * s; fp.pos.z -= sn * s }
        else { const s = lf + b.back + 0.3 < b.front + 0.3 - lf ? -pf : pf; fp.pos.x += sn * s; fp.pos.z += cs * s }
      }
    }
    // being pushed out of someone standing by a shop front must not put you through the façade
    fp.pos.x = Math.max(-STREET.x, Math.min(STREET.x, fp.pos.x))
    fp.pos.z = Math.max(STREET.zMin, Math.min(STREET.zMax, fp.pos.z))
    }
    nav.player.copy(fp.pos) // the sun's shadow frustum follows the player

    stepPhase += dt * 6.5 * Math.sqrt(fp.moving) // cadence rises with speed, more slowly than speed (longer strides)
    const bob = reduced ? 0 : Math.sin(stepPhase) * 0.02 * Math.min(1, fp.moving / WALK)
    fp.pos.y += (groundY(fp.pos.z) - fp.pos.y) * Math.min(1, dt * 12) // step up onto / down off the kerb
    camera.position.set(fp.pos.x, fp.pos.y + fp.eye + bob, fp.pos.z)
    // the flinch when the police fire: a short kick and shake, decaying (off with reduced motion)
    const sh = reduced ? 0 : story.shake
    story.shake = Math.max(0, story.shake - dt * 0.9)
    e.set(fp.pitch + sh * sh * (0.06 + 0.02 * Math.sin(performance.now() * 0.09)), fp.yaw + sh * sh * 0.015 * Math.sin(performance.now() * 0.13), 0)
    camera.quaternion.setFromEuler(e)
  })
  return null
}
