import { Vector3 } from 'three'

// Shared mutable state between the 3D scene and input handlers (kept out of React for per-frame speed).
export const nav = {
  player: new Vector3(4, 0, 2),
  target: null as Vector3 | null,
  keys: new Set<string>(),
}

export const BOUNDS = { x: 42, z: 8.1 }
export const KIOSK = { id: 'kiosk', x: 34, z: 6.9 }
export const STATION = { x: -25, z: -3.5, r: 5.5 }

if (import.meta.env.DEV) (window as unknown as { __nav: typeof nav }).__nav = nav
