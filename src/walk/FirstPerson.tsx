import { useEffect } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Euler, Vector3 } from 'three'
import { nav, TRAM } from '../lib/nav'
import { STREET, chen, fp, groundY } from './scene'
import { POLES } from './LouzaSection'

const WALK = 1.4, HURRY = 2.6
const reduced = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches
const e = new Euler(0, 0, 0, 'YXZ'), f = new Vector3(), r = new Vector3()

/**
 * First-person walking (design v2 §2): click to lock the pointer, mouse to look (pitch ±75°),
 * WASD / arrows to walk at 1.4 m/s, Shift to hurry. Head-bob 2 cm (off with reduced motion).
 */
export default function FirstPerson({ paused }: { paused: boolean }) {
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

  useFrame(({ clock }, rawDt) => {
    const dt = Math.min(rawDt, 0.05)
    const k = nav.keys
    let mx = 0, mz = 0
    if (!paused) {
      if (k.has('KeyW') || k.has('ArrowUp')) mz += 1
      if (k.has('KeyS') || k.has('ArrowDown')) mz -= 1
      if (k.has('KeyA') || k.has('ArrowLeft')) mx -= 1
      if (k.has('KeyD') || k.has('ArrowRight')) mx += 1
    }
    const len = Math.hypot(mx, mz)
    const speed = len ? (k.has('ShiftLeft') || k.has('ShiftRight') ? HURRY : WALK) : 0
    fp.moving += (speed - fp.moving) * Math.min(1, dt * 8)
    if (len) {
      f.set(-Math.sin(fp.yaw), 0, -Math.cos(fp.yaw))
      r.set(Math.cos(fp.yaw), 0, -Math.sin(fp.yaw))
      fp.pos.addScaledVector(f, (mz / len) * fp.moving * dt).addScaledVector(r, (mx / len) * fp.moving * dt)
    }
    // the street's edges, the tram, and Chen Liang are solid
    fp.pos.x = Math.max(-STREET.x, Math.min(STREET.x, fp.pos.x))
    fp.pos.z = Math.max(STREET.zMin, Math.min(STREET.zMax, fp.pos.z))
    const ox = TRAM.half + 0.35 - Math.abs(fp.pos.x - nav.tramX), oz = TRAM.width + 0.35 - Math.abs(fp.pos.z - TRAM.z)
    if (ox > 0 && oz > 0) { if (ox < oz) fp.pos.x += Math.sign(fp.pos.x - nav.tramX || 1) * ox; else fp.pos.z += Math.sign(fp.pos.z - TRAM.z || 1) * oz }
    const dx = fp.pos.x - chen.pos.x, dz = fp.pos.z - chen.pos.z, d = Math.hypot(dx, dz)
    if (d < 0.75 && d > 1e-4) { fp.pos.x = chen.pos.x + (dx / d) * 0.75; fp.pos.z = chen.pos.z + (dz / d) * 0.75 }
    for (const [px, pz] of POLES) { // telegraph poles are solid
      const ex = fp.pos.x - px, ez = fp.pos.z - pz, ed = Math.hypot(ex, ez)
      if (ed < 0.42 && ed > 1e-4) { fp.pos.x = px + (ex / ed) * 0.42; fp.pos.z = pz + (ez / ed) * 0.42 }
    }
    nav.player.copy(fp.pos) // the sun's shadow frustum follows the player

    const bob = reduced ? 0 : Math.sin(clock.elapsedTime * 11.5) * 0.02 * Math.min(1, fp.moving / WALK)
    fp.pos.y += (groundY(fp.pos.z) - fp.pos.y) * Math.min(1, dt * 12) // step up onto / down off the kerb
    camera.position.set(fp.pos.x, fp.pos.y + fp.eye + bob, fp.pos.z)
    e.set(fp.pitch, fp.yaw, 0)
    camera.quaternion.setFromEuler(e)
  })
  return null
}
