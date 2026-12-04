import { Vector3 } from 'three'

// Shared mutable state between the 3D scene and input handlers (kept out of React for per-frame speed).
export const nav = {
  player: new Vector3(4, 0, 6.2), // spawn on the south pavement, off the tram track
  keys: new Set<string>(),
  tramX: -30,
}

export const TRAM = { z: 1.7, half: 4.15, width: 1.1 }
