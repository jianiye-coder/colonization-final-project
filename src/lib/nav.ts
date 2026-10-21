import { createRef } from 'react'
import { Vector3 } from 'three'

/** Stable DOM layer for drei <Html> world labels (a changing target makes drei unmount/remount its roots). */
export const labelLayer = createRef<HTMLDivElement>()

// Shared mutable state between the 3D scene and input handlers (kept out of React for per-frame speed).
export const nav = {
  player: new Vector3(4, 0, 6.2), // spawn on the south pavement, off the tram track
  target: null as Vector3 | null,
  keys: new Set<string>(),
  tramX: -30,
}

export const BOUNDS = { x: 42, z: 8.1 }
export const KIOSK = { id: 'kiosk', x: 34, z: 6.9 }
export const TRAM = { z: 1.7, half: 4.15, width: 1.1 }
export const STATION = { x: -25, z: -3.5, r: 8 }
