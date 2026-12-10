/**
 * Who is on Nanking Road outside Louza on the morning of 30 May 1925 (design v2, street population).
 * Everyone here is a composite character, not a real person. Clothing and colours follow
 * docs/research/architecture-1925.md §7. Models: blender/people_build.py → public/models/people/.
 *
 * Game axes: x east, z south (north pavement z −5…−8.6, south pavement z 5…8.6, kerb at |z| = 5).
 * Tints recolour a model's garment slots (1 upper, 2 lower, 3 hat, 4 accent / cart body).
 */
export const PEOPLE_V = 4 // bump when GLB clips or structure change (cache-busting)

export type Tints = Partial<Record<1 | 2 | 3 | 4, string>>
/** walk: which captured walk clip (default 'Walk'; 'WalkB' = a second actor, given to look-alike twins). */
export type Walker = { kind: 'walker'; id: string; model: string; side: 'n' | 's'; dir: 1 | -1; x: number; pace?: number; walk?: string; tint?: Tints; who: string }
export type Stander = { kind: 'stand'; id: string; model: string; x: number; z: number; yaw: number; clip?: string; tint?: Tints; who: string; look?: number }
export type Rickshaw = { kind: 'rickshaw'; id: string; model: string; dir: 1 | -1; x: number; passenger?: { model: string; tint?: Tints }; tint?: Tints; who: string }
export type CastMember = Walker | Stander | Rickshaw

/** Pavement lanes (z) by side and direction; walkers step out of them to pass obstacles. */
export const LANES = { n: { 1: -5.95, [-1]: -6.95 }, s: { 1: 7.0, [-1]: 7.85 } } as const
export const PAVE_BAND = { n: [-8.2, -5.6], s: [5.6, 8.2] } as const
/** Walkers turn round here (the Blender section is x −32…28). */
export const TURN = { west: -30.5, east: 26.5 }
/** Rickshaw lanes: traffic kept left in the Settlement, so eastbound runs on the north side of the road. */
export const RICKSHAW_LANE = { 1: -3.6, [-1]: 3.6 } as const
export const RICKSHAW_SPAN = { west: -48, east: 46 }

const deg = Math.PI / 180

export const CAST: CastMember[] = [
  // --- walkers, both pavements, both ways
  { kind: 'walker', id: 'w1', model: 'jacket_a', side: 'n', dir: 1, x: -24, who: 'A carter in an indigo short jacket (短打), head shaved close.' },
  { kind: 'walker', id: 'w2', model: 'jacket_a', side: 's', dir: -1, x: 14, pace: 0.96, walk: 'WalkB', tint: { 1: '#5d6470', 2: '#222428' }, who: 'A labourer in a faded grey-blue jacket.' },
  { kind: 'walker', id: 'w3', model: 'jacket_b', side: 's', dir: 1, x: -16, who: 'A shop hand in unbleached cotton and a black skullcap (瓜皮帽).' },
  { kind: 'walker', id: 'w4', model: 'jacket_b', side: 'n', dir: -1, x: 20, pace: 1.03, walk: 'WalkB', tint: { 1: '#3e3a34', 2: '#2a2622' }, who: 'An older man in a dark cotton jacket.' },
  { kind: 'walker', id: 'w5', model: 'gown_b', side: 'n', dir: -1, x: -6, who: 'A student in a blue cotton long gown (长衫) and felt hat.' },
  { kind: 'walker', id: 'w6', model: 'gown_b', side: 's', dir: 1, x: 22, pace: 0.95, walk: 'WalkB', tint: { 1: '#7d7f7b', 3: '#2c2a27' }, who: 'A clerk in a grey gown.' },
  { kind: 'walker', id: 'w7', model: 'western_a', side: 's', dir: -1, x: -8, who: 'A young British resident in a linen suit and straw boater.' },
  { kind: 'walker', id: 'w8', model: 'western_b', side: 'n', dir: 1, x: 8.5, pace: 0.97, who: 'An older Western merchant in a tussore suit and panama.' },
  { kind: 'walker', id: 'w9', model: 'woman_a', side: 'n', dir: 1, x: -14, who: 'A girl student in a pale-blue jacket and black skirt (文明新装), bobbed hair.' },
  { kind: 'walker', id: 'w10', model: 'woman_b', side: 's', dir: -1, x: 24, pace: 0.97, who: 'A woman in a dark jacket and trousers (袄裤), hair in a bun.' },
  // --- standing: shop doorways, two men talking
  { kind: 'stand', id: 's1', model: 'gown_a', x: -5.2, z: 8.15, yaw: 180 * deg, clip: 'IdleB', who: 'A shop assistant in a grey gown and black waistcoat (马甲), at his door.' },
  { kind: 'stand', id: 's2', model: 'gown_a', x: 17.6, z: -8.15, yaw: 0, clip: 'Idle', tint: { 1: '#e6e1d4', 4: '#22201f' }, who: 'A shop assistant in a white summer gown.' },
  { kind: 'stand', id: 's3', model: 'jacket_b', x: -24.3, z: 7.0, yaw: 100 * deg, clip: 'Idle', tint: { 1: '#4b4a44' }, who: 'Two men talking outside a shop.' }, // a metre out from the shop fronts: by the façade a hanging sign came between them (Jenny)
  { kind: 'stand', id: 's4', model: 'gown_b', x: -23.5, z: 6.95, yaw: -80 * deg, clip: 'IdleB', tint: { 1: '#5f6f7c' }, who: 'Two men talking outside a shop.' },
  // --- Old Xu (N1) behind his shoulder-pole load; the sentries at the Louza gate
  { kind: 'stand', id: 'xu', model: 'xu', x: 7, z: -7.75, yaw: 0, clip: 'Idle', look: 5, who: 'Old Xu, who sells tea eggs and roasted sweet potatoes (npcs.json N1).' },
  { kind: 'stand', id: 'sikh', model: 'sikh', x: -19.2, z: -8.05, yaw: 0, clip: 'AtEase', look: 9, who: 'A Sikh constable of the Shanghai Municipal Police on gate duty.' },
  { kind: 'stand', id: 'cop', model: 'constable', x: -15.8, z: -8.05, yaw: 0, clip: 'Watch', look: 9, who: 'A Chinese constable of the SMP on gate duty.' },
  // --- rickshaws
  { kind: 'rickshaw', id: 'r1', model: 'puller_a', dir: 1, x: -20, passenger: { model: 'western_b' }, who: 'A puller with a Western passenger.' },
  { kind: 'rickshaw', id: 'r2', model: 'puller_b', dir: -1, x: 12, passenger: { model: 'woman_b', tint: { 1: '#5a4e45' } }, who: 'A public rickshaw (yellow body) with a woman passenger.' },
  { kind: 'rickshaw', id: 'r3', model: 'puller_a', dir: -1, x: -34, tint: { 1: '#59616b', 3: '#b39a62' }, who: 'An empty rickshaw looking for a fare.' },
  { kind: 'rickshaw', id: 'r4', model: 'puller_b', dir: 1, x: 30, tint: { 1: '#3e4c63', 4: '#2b211b' }, who: 'An empty private rickshaw.' },
]

export const MODELS = [...new Set(CAST.flatMap((c) => (c.kind === 'rickshaw' && c.passenger ? [c.model, c.passenger.model] : [c.model])))]
/** Art-direction trials: ?people=comic (Jenny's reference: clean line art, drawn faces, flat colour, one shadow
 * tone; public/models/people_comic, built with PEOPLE_STYLE=comic) or ?people=ink (bolder picture-book ink;
 * people_ink). ?people=native: the eight townspeople built with the native Blender pipeline
 * (blender/native/game_export.py → public/models/people_native/, same bones, clips, slots and LOD as the
 * models they stand in for); Old Xu, the sentries and the pullers stay as they are. Anything else: the default models. */
// dev only: the trial models are left out of the production build (vite.config.js)
const styleParam = import.meta.env.DEV && typeof location !== 'undefined' ? new URLSearchParams(location.search).get('people') : null
export const PEOPLE_STYLE: 'comic' | 'ink' | 'real' = styleParam === 'comic' ? 'comic' : styleParam === 'ink' ? 'ink' : 'real'
/** ?people=native keeps the 'real' rendering path; only the eight models' URLs change. */
export const NATIVE_PEOPLE = styleParam === 'native'
export const NATIVE_MODELS = new Set(['jacket_a', 'jacket_b', 'gown_a', 'gown_b', 'western_a', 'western_b', 'woman_a', 'woman_b'])
export const NATIVE_V = 2
export const modelUrl = (m: string) =>
  NATIVE_PEOPLE && NATIVE_MODELS.has(m)
    ? `/models/people_native/${m}.glb?v=${NATIVE_V}`
    : `/models/${PEOPLE_STYLE === 'real' ? 'people' : `people_${PEOPLE_STYLE}`}/${m}.glb?v=${PEOPLE_V}`
