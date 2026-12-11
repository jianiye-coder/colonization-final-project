import { Vector3 } from 'three'
import type { Beat } from './scene'
import type { BhagFire, BhagNoon, BhagSign } from './bhag'
import type { LyleAsk, LyleNoon, LyleWrote } from './lyle'

/**
 * Zhou Desheng's day after the hire (design v2 §1 beats), as one state machine shared by the 3D side
 * (Story.tsx, ChenActor, FirstPerson) and the page (WalkPage):
 *
 *   morning ─hire→ pull (you pull Chen Liang east) ─near the constable→ checkpoint (noon choice)
 *   → afternoon (the crowd outside Louza, Chen Liang speaks, then goes to the gate)
 *   → gate (warning; stay or pull out) → volley → after (carry him or not) → photo → record.
 *
 * Everything here is fiction set inside the documented frame, except lines tagged 'fact'.
 */
export type Stage = 'morning' | 'pull' | 'checkpoint' | 'post' | 'stroll' | 'office' | 'afternoon' | 'gate' | 'volley' | 'after' | 'photo'
/** Whose day: Zhou Desheng (the puller), Bhag Singh (the constable, ?as=bhag) or Edward Lyle (the merchant, ?as=lyle). */
export type Who = 'zhou' | 'bhag' | 'lyle'
export type Noon = 'hide' | 'hand' | 'lane'
export type GateAct = 'carry' | 'stay' | 'flee'

export const story = {
  as: 'zhou' as Who,
  stage: 'morning' as Stage,
  t: 0, // seconds since the stage began (Story.tsx advances it)
  noon: null as Noon | null,
  act: null as GateAct | null,
  /** Bhag Singh's choices: at the corner, at the order, over the statement (bhag.ts). */
  bhag: { noon: null as BhagNoon | null, fire: null as BhagFire | null, sign: null as BhagSign | null,
    /** at the corner, the cushion of the stopped rickshaw: lifted at a corner (wave), lifted (search), let fall again (down),
     * or the bundle taken (taken). WalkPage sets it from the line on screen; Story steps you to the seat and shows it. */
    lift: null as null | { kind: 'corner' | 'up' | 'down' | 'taken'; t: number } },
  /** a line of Sergeant Rowe's is on screen (WalkPage): on Bhag's morning he gestures across the road while he says it */
  roweSays: false,
  /** Edward Lyle's choices (lyle.ts), and where he is in the afternoon: met = the sergeant has stopped Mr. Chen; behind = behind the line. */
  lyle: { noon: null as LyleNoon | null, ask: null as LyleAsk | null, wrote: null as LyleWrote | null, met: false, behind: false,
    /** the sergeant walking you in through the gate: how far along ESCORT you are (Story moves you both; WalkPage starts it) */
    escort: null as null | { s: number; out?: boolean; done?: boolean } }, // out: walked out again after the firing (done: arrived)
  /** Things the player can't walk through that aren't in the crowd: the constable at the crossing. */
  solids: [] as { x: number; z: number; r: number }[],
  /** The cart you pull (pull / checkpoint): hitch at you, body trailing. Chen rides at its seat. */
  cart: { on: false, pos: new Vector3(), yaw: 0, seat: new Vector3(), seatYaw: 0 },
  shake: 0, // camera flinch, decays in FirstPerson
  /** Zhou's 'carry': Chen Liang in the seat, and you pulling him away east at a run (WalkPage starts it, Story and FirstPerson follow it). */
  escape: false,
  /** Bhag's morning: when you last pushed against the edge of your post (FirstPerson's tether); WalkPage says why you can't go on */
  tetherAt: 0,
  /** the beat and line on screen (WalkPage sets them), for what the street shows while a line is read */
  beat: '', line: 0,
  /** Bhag's morning: story.t when you waved the rickshaw on (it pulls away east); null while it stands at your corner */
  release: null as number | null,
  /** after the firing: two of his classmates come for him (story.t when the line says so; WalkPage sets it) */
  fetch: null as number | null,
  /** Zhou's 'stay': back at the kerb, your rickshaw is on its side, a shaft split (WalkPage sets it under a fade) */
  tipped: false,
  paused: false, // Esc in the afternoon: the clock waits for you (WalkPage sets it)
  /** Lyle's day: Mr. Wu is saying "(he nods at a printed sheet pasted on his shutter)" (WalkPage sets it; Story.tsx turns him to it). */
  wuNod: false,
}

/** Zhou's lane: the alley mouth on the north side (its x), and where you stop in front of it */
export const LANE = { x: 16.6, stand: { x: 17.0, z: -4.4 } }
export const CHECKPOINT = { x: 24, z: -1.6 } // the Sikh constable at the Chekiang Road corner (compressed)
export const GATE = { x: -16.5, z: -8.0 } // the Louza Station gate (between the piers at x −19.7 and −14.1)
/** Where Chen Liang speaks: on the north pavement east of the gate; on Bhag Singh's day at the front of the crowd,
 * 3 m in front of the line (from the line you can look but not walk, and the pavement spot is 80 degrees to the side).
 * Read when used (Story.tsx places the crowd round it, ChenActor.tsx stands him there): story.as comes from the URL. */
const SPEAK_PAVEMENT = { x: -9.5, z: -6.6 }
const SPEAK_LINE = { x: -15.6, z: -5.3 }
export const SPEAK = {
  get x() { return story.as === 'bhag' ? SPEAK_LINE.x : SPEAK_PAVEMENT.x },
  get z() { return story.as === 'bhag' ? SPEAK_LINE.z : SPEAK_PAVEMENT.z },
}
export const GATEPOST = { x: -12.9, z: -7.0 } // where he is after the firing: the east pier, in front of Dong Chong (where the blood was, by the 1925 accounts)

export const resetStory = () => {
  story.stage = 'morning'; story.t = 0; story.noon = null; story.act = null; story.solids = []; story.shake = 0; story.paused = false
  story.bhag.noon = null; story.bhag.fire = null; story.bhag.sign = null; story.bhag.lift = null; story.roweSays = false // story.as stays: it comes from the URL
  story.lyle.noon = null; story.lyle.ask = null; story.lyle.wrote = null; story.lyle.met = false; story.lyle.behind = false; story.lyle.escort = null
  story.cart.on = false; story.escape = false; story.release = null; story.fetch = null; story.tipped = false
}

/** Noon at Chekiang Road (design v2: "hide the bundle, hand it over, or throw it in a lane"). */
export const NOON: Record<string, Beat> = {
  approach: {
    lines: [
      { who: '', text: 'At the Chekiang Road corner a Sikh constable has stopped the rickshaw in front of yours. He lifts its seat cushion and looks underneath.', tag: 'fiction' },
      { who: 'Chen Liang', text: '(quietly) He is searching them. What do we do?', tag: 'fiction', talk: true },
      { who: '', text: 'If he finds them under your seat, the number he writes down is yours.', tag: 'fiction' }, // what is at stake, before the choice (clarity review)
    ],
    choices: [
      { key: '1', label: 'Push the bundle under the cushion and keep going', next: 'hide' },
      { key: '2', label: 'Stop and hand the bundle to the constable', next: 'hand' },
      { key: '3', label: 'Turn into the lane and throw the bundle away', next: 'lane' },
    ],
  },
  hide: {
    lines: [
      { who: '', text: 'You push the bundle down behind the student’s back and pull up to the constable.', tag: 'fiction' },
      { who: 'The constable', text: '(in Shanghainese, a few words learned for the job) Stop. Get down.', tag: 'fiction' },
      { who: '', text: 'He lifts the corner of the cushion. Printed paper. He looks at it, then at the student, then across the road at his British sergeant, who is watching the traffic and not you.', tag: 'fiction' },
      { who: '', text: 'He lets the cushion fall and waves you on.', tag: 'fiction' },
      { who: '', text: 'You do not look back until the corner is behind you. The student pays the whole fare, and twenty coppers more.', tag: 'fiction' },
    ],
    end: true,
  },
  hand: {
    lines: [
      { who: '', text: 'You stop in front of the constable and hold the bundle out before he asks.', tag: 'fiction' },
      { who: '', text: 'He opens one corner and does not read it. He writes your licence number in his notebook: 4127. The student is told to go.', tag: 'fiction' },
      { who: '', text: 'The student puts the fare on the seat and walks off into the crowd without a word.', tag: 'fiction' },
      { who: '', text: 'Your number is in a police notebook now. A fine, perhaps, or nothing. You will find out at the end of the month.', tag: 'fiction' },
    ],
    end: true,
  },
  lane: {
    lines: [
      { who: '', text: 'Before the corner you turn into the mouth of a lane and stop.', tag: 'fiction' },
      { who: 'Chen Liang', text: 'What are you doing? We sat up two nights printing those.', tag: 'fiction', talk: true },
      { who: '', text: 'You throw the bundle behind a stack of baskets. At the corner the constable lifts your cushion, finds nothing, and waves you on.', tag: 'fiction' },
      { who: '', text: 'The student pays and gets down without a word. Behind you in the lane, a boy is already picking up the sheets and reading them.', tag: 'fiction' },
    ],
    end: true,
  },
}

/** The card between noon and the afternoon. */
export const AFTERNOON_CARD = {
  kicker: '30 May 1925 · afternoon',
  title: 'A little after three',
  text: [
    'Since two o’clock the police have been arresting student speakers on Nanking Road and taking them into Louza Police Station. By evening they will be holding about fifty.',
    'Word comes along the street that students have been taken to Louza. You leave your rickshaw at the kerb and go to see whether this morning’s student is one of them.',
  ],
}

/** Timed lines in the afternoon (seconds into the stage); they play out on their own while you move. */
export type Cue = { at: number; who: string; text: string; talk?: boolean; stage?: Stage; sfx?: 'chant' } // sfx: a sound with the line (the crowd's slogan)
export const AFTERNOON_CUES: Cue[] = [
  { at: 2, who: '', text: 'The pavement outside the station is packed. Somewhere ahead, a voice you know.' },
  { at: 7, who: 'Chen Liang', text: 'Gu Zhenghong was a worker. They shot him at the mill, and when we spoke his name in the street, they arrested us for it!', talk: true },
  { at: 14, who: 'Chen Liang', text: 'They have our classmates in that station, and we have come to ask for them back.', talk: true },
  { at: 21, who: '', text: 'The crowd takes up the shout: “打倒帝國主義！收回租界！” (Down with imperialism! Take back the Settlement!)', sfx: 'chant' },
  { at: 27, who: '', text: 'The student from this morning pushes toward the gate, and the crowd moves with him.' },
]
export const GATE_CUES: Cue[] = [
  { at: 1, who: '', text: 'Across the gate stands a line of constables, Sikh and Chinese, with rifles. A British inspector stands in front of them.' },
]
export const GATE_CHOICE_AT = 10.5 // seconds into the gate stage (after the narrated opening line has been said)
export const GATE_CHOICE: Beat = {
  lines: [{ who: '', text: 'A British inspector shouts something. Over the noise you catch one word, “Stop,” and nothing else. Behind you, people are still pushing forward.', tag: 'fiction' }],
  choices: [
    { key: '1', label: 'Stay with the crowd at the gate', next: 'stay' },
    { key: '2', label: 'Get back to your rickshaw and pull out', next: 'flee' },
  ],
}
export const GATE_CHOICE_SECONDS = 9 // about ten seconds from the warning to the firing (Everson's own figure); if you don't choose, the crowd decides

export const AFTER: Record<string, Beat> = {
  ask: {
    lines: [
      { who: '', text: 'Then it is quiet. The crowd has run. On the road in front of the gate: hats, a shoe, the students’ leaflets, and people lying where they fell. They do not get up.', tag: 'fiction' },
      { who: '', text: 'Four people were killed here on the spot, and many more were wounded.', tag: 'fact' },
      { who: '', text: 'The student from this morning is sitting against the gate pier, holding his shoulder.', tag: 'fiction' },
    ],
    choices: [
      { key: '1', label: 'Run to him and lift him into your rickshaw', next: 'carry' },
      { key: '2', label: 'Stay where you are', next: 'stay' },
    ],
  },
  carry: {
    lines: [
      { who: '', text: 'He gets up, holding his shoulder, and climbs into the seat where his bundle was this morning. You pull.', tag: 'fiction' },
      { who: '', text: 'Someone shouts at you in English. You do not stop.', tag: 'fiction' },
      { who: '', text: 'At the Shantung Road Hospital a nurse takes him from you.', tag: 'fiction' },
    ],
    end: true,
  },
  stay: {
    lines: [
      { who: '', text: 'The inspector comes forward from the line, shouting. Someone pulls you back by the arm. When you look again, two students are carrying him away.', tag: 'fiction' },
      { who: '', text: 'When you get back to the kerb, your rickshaw is lying on its side in the road. The company will want its rent tonight all the same.', tag: 'fiction' },
    ],
    end: true,
  },
  flee: {
    lines: [
      { who: '', text: 'You push back through the crowd to the kerb, turn the shafts, and pull for Chekiang Road.', tag: 'fiction' },
      { who: '', text: 'You still have the rickshaw. You do not have the rent.', tag: 'fiction' },
    ],
    end: true,
  },
}
