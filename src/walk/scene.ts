import { Vector3 } from 'three'

export const PAVE_Y = 0.12 // pavement height above the road (kerb 12 cm, as built in Blender)

/** Shared per-frame state for the first-person slice (kept out of React for speed). */
export const fp = {
  pos: new Vector3(11, 0, 4.6),
  yaw: Math.PI / 2, // facing west (-x), toward Louza Station
  pitch: -0.04,
  eye: 1.62, // Zhou Desheng's eye height
  moving: 0, // current speed, m/s
  locked: false,
}

export const chen = {
  pos: new Vector3(3, PAVE_Y, 5.9),
  yaw: -Math.PI / 2,
  state: 'pace' as 'pace' | 'attend' | 'talk' | 'board' | 'ride' | 'alight' | 'leave' | 'carried' | 'hand' | 'speak' | 'go' | 'hurt' | 'down' | 'gone',
  next: 'talk' as 'talk' | 'leave' | 'board', // after getting down out of the rickshaw ('alight'): stand there facing you, or walk off
  leaveTo: new Vector3(14, 0.06, -6.4), // where he walks off to ('leave'), out of sight
  talking: false, // a line of his is on screen: Talk clip + jaw
  offering: false, // Lyle's morning: he holds his handbills out to passers-by (only once the line says so)
  back: new Vector3(999, 0, 999), // his upper back, while he sits hurt at the pier (ChenActor): where Mr. Chen's hand goes
}

/** People the player can't walk through (filled each frame by Population): circles, and oriented boxes
 * for rickshaws (local +z = forward; extents front/back along it, hx to each side). */
export const crowd: {
  circles: { x: number; z: number; r: number }[]
  boxes: { x: number; z: number; yaw: number; hx: number; front: number; back: number }[]
} = { circles: [], boxes: [] }

/** Your own rickshaw standing at the kerb (Zhou's morning), for the street's rickshaws to pull out round. x is
 * its hitch end; the cart trails 2.3 m behind it. */
export const parked = { on: false, x: 0, z: 0, x0: 0, x1: 0 }

export const STREET = { x: 42, zMin: -8.1, zMax: 8.1 }
export const PACE = { a: new Vector3(0, PAVE_Y, 5.9), b: new Vector3(6.5, PAVE_Y, 5.9) }
export const WALK_SPEED = 0.88 // m/s, measured from the Walk clip's planted foot (review B2)
export const ATTEND_DIST = 7
export const RELEASE_DIST = 8.5 // hysteresis: he keeps attending until you're further than this
/** Ground height under a point: pavements are raised 6 cm (|z| > 5). */
export const groundY = (z: number) => (Math.abs(z) > 5 ? PAVE_Y : 0)
export const TALK_DIST = 2.8

export type Line = { who: string; text: string; tag: 'fact' | 'interpretation' | 'fiction'; talk?: boolean }
export type Beat = { lines: Line[]; choices?: { key: string; label: string; next: string }[]; end?: boolean }

/** Zhou's morning, beat 1 (fiction, inside the documented situation: students distributing handbills, May 1925). */
export const SCRIPT: Record<string, Beat> = {
  hire: {
    lines: [
      { who: 'Chen Liang', text: 'You — are you free? Chekiang Road corner. Quickly, please.', tag: 'fiction', talk: true },
      { who: '', text: 'A student, by his cap and jacket. He hurries to your rickshaw with a cloth bundle, sets it on the seat and sits on it. Printed sheets show at the edge. For days now the police have been arresting students for handing out leaflets.', tag: 'fiction' },
      { who: 'Chen Liang', text: 'If a constable stops us, tell him these are my schoolbooks.', tag: 'fiction', talk: true },
    ],
    choices: [
      { key: '1', label: 'Take him, and don’t ask', next: 'take' },
      { key: '2', label: 'Ask him: “What is really in the bundle?”', next: 'ask' },
    ],
  },
  ask: {
    lines: [
      { who: 'Chen Liang', text: 'Just words. The name of a worker shot at a Japanese mill two weeks ago — Gu Zhenghong.', tag: 'fiction', talk: true },
      { who: 'Chen Liang', text: 'People should know it. That is all. Will you take me or not?', tag: 'fiction', talk: true },
      { who: '', text: 'Gu Zhenghong was shot at the Naigai Wata mill on 15 May 1925 and died of his wounds. Students spoke about his death across the city in the following weeks.', tag: 'fact' },
    ],
    choices: [{ key: '1', label: 'Take him', next: 'take' }],
  },
  take: {
    lines: [
      { who: 'Chen Liang', text: 'Thank you. Go by Chekiang Road — and not too fast past the constable.', tag: 'fiction', talk: true },
      { who: '', text: 'The fare won’t cover today’s rent, but it is a start. You lift the shafts and pull. The bundle of leaflets is under your passenger.', tag: 'fiction' },
      { who: '', text: 'Ahead, at the Chekiang Road crossing, a Sikh constable in a red turban is stopping rickshaws and looking under the seats.', tag: 'fiction' },
    ],
    end: true,
  },
}

/** Fresh state on every visit (module state otherwise survives navigation; review B5). */
export function resetScene() {
  fp.pos.set(11, 0, 4.6); fp.yaw = Math.PI / 2; fp.pitch = -0.04; fp.moving = 0
  chen.pos.set(3, PAVE_Y, 5.9); chen.yaw = -Math.PI / 2; chen.state = 'pace'; chen.talking = false
}
