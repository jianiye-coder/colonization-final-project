import type { Beat } from './scene'
import type { Cue } from './day'

/**
 * Bhag Singh's day (design v2 §1, the constable): traffic duty at the Chekiang Road corner in the morning,
 * a place in the rifle line across the Louza gateway in the afternoon, and a statement typed in English in
 * the evening. The same frame as Zhou Desheng's day, seen from the other side of the gate.
 * Bhag Singh, Sergeant Rowe, Chen Liang and the puller are composites; the inspector is Everson, who appears
 * only in his documented acts (the warning he later testified to, the order to fire) and is never named here.
 */
export type BhagNoon = 'search' | 'wave' | 'name'
export type BhagFire = 'fire' | 'lower'
export type BhagSign = 'sign' | 'refuse'

export const BHAG_INTRO = {
  title: 'You are Bhag Singh',
  credit: 'Nanking Road looking west, from Shanghai of Today (Kelly & Walsh, 1927). Public domain.',
  body: [
    { text: 'You are a constable of the Shanghai Municipal Police, number 263. You came from a village near Amritsar four years ago, after the army. Most of your pay goes home to the Punjab.', tag: 'fiction' as const },
    { text: 'The Settlement police had employed Sikh constables since 1884, most of them recruited directly from the Punjab. They were paid more than Chinese constables and less than European ones, and no Indian, whatever his rank, gave orders to a European.', tag: 'fact' as const },
    { text: 'After this day, you can return to experience the same afternoon from two other perspectives. You cannot change what happens on 30 May. You can only change what it costs you, and what gets written down.', tag: 'interpretation' as const },
  ],
}

/** Morning at the corner (timed lines; the sergeant shouts from across the road). */
export const POST_CUES: Cue[] = [
  { at: 1.5, who: 'Sergeant Rowe', text: '(from across the road) Two-six-three! Every ricsha that comes past, look under the seat. Handbills. Anything printed.' },
  { at: 8, who: '', text: 'Your Shanghainese is twenty words long: stop, get down, where to, go. It is enough for this.' },
  { at: 15, who: '', text: 'An old woman with a basket of eggs. Under her cushion, a towel. You wave her on. Across the road the sergeant nods.' },
]
export const POST_RICKSHAW_AT = 20 // seconds into the morning: Zhou Desheng's rickshaw comes up from the west

export const BHAG_NOON: Record<string, Beat> = {
  stop: {
    lines: [
      { who: '', text: 'The next rickshaw comes up from the west. The puller is thin, about your age, and keeps his eyes on the road. His passenger is a student in a cap, sitting very straight.', tag: 'fiction' },
      { who: '', text: 'The puller stops before you raise your hand. The student looks at your turban, and then past you.', tag: 'fiction' },
    ],
    choices: [
      { key: '1', label: 'Lift the cushion and search properly', next: 'search' },
      { key: '2', label: 'Wave them through', next: 'wave' },
      { key: '3', label: 'Take only the passenger’s name', next: 'name' },
    ],
  },
  search: {
    lines: [
      { who: '', text: 'Under the cushion, a cloth bundle of printed sheets: words you cannot read, and a drawing of a man lying on the ground.', tag: 'fiction' },
      { who: 'Sergeant Rowe', text: 'Good man. Bring it here.', tag: 'fiction' },
      { who: '', text: 'The sergeant takes the bundle and tells the student to go home. He writes the puller’s licence number in his own notebook.', tag: 'fiction' },
      { who: '', text: 'The student says something to you in Chinese as he gets down. You do not know the words. You know the tone.', tag: 'fiction' },
    ],
    end: true,
  },
  wave: {
    lines: [
      { who: '', text: 'You lift the corner of the cushion an inch. Printed paper. The student is looking at you now.', tag: 'fiction' },
      { who: '', text: 'You let the cushion fall. Across the road the sergeant is watching a motorcar. You wave them on.', tag: 'fiction' },
      { who: '', text: 'The puller does not look back. If the sergeant saw, he will say so tonight, in front of the others.', tag: 'fiction' },
    ],
    end: true,
  },
  name: {
    lines: [
      { who: 'You', text: '(in Shanghainese) Name.', tag: 'fiction' },
      { who: 'Chen Liang', text: 'Chen Liang. Shanghai University.', tag: 'fiction', talk: true },
      { who: '', text: 'He says it slowly, so you can write it. He wants it written.', tag: 'fiction' },
      { who: '', text: 'You write it in your notebook in Gurmukhi letters, the only ones you write well. You do not lift the cushion. Across the road the sergeant sees you writing and is satisfied.', tag: 'fiction' },
    ],
    end: true,
  },
}

export const BHAG_AFTERNOON_CARD = {
  kicker: '30 May 1925 · afternoon',
  title: 'Louza Station, a little after three',
  text: [
    'Since two o’clock you have been at Louza, helping take arrested students into the charge room. They did not fight. A crowd followed them to the gate.',
    'Now the reserve is turned out. You are given a rifle and a place in the line across the gateway, between a Sikh constable from your own district and a Chinese constable whose name you never learned.',
  ],
}

/** In the line (you can look, not walk): the crowd in front, the student from the rickshaw speaking. */
export const LINE_CUES: Cue[] = [
  { at: 2, who: '', text: 'From the gateway the street is a wall of faces. The students are at the front.' },
  { at: 8, who: 'Chen Liang', text: 'Gu Zhenghong was a worker. He was shot at the mill, and when we said his name, they arrested us for it.', talk: true },
  { at: 15, who: '', text: 'It is the student from the rickshaw. He sees you in the line. He does not stop speaking.' },
  { at: 21, who: '', text: 'Someone near the front shouts at you: “Red-head Ah San,” red for the turban. It is what Shanghai calls the Indian constables, and not kindly. It is not the first time today.' },
  { at: 27, who: '', text: 'The crowd presses toward the gate.' },
]
export const LINE_GATE_CUES: Cue[] = [
  { at: 1, who: '', text: 'The inspector beside you shouts. You catch one word: “Stop.” Afterwards he will testify that he shouted, in Shanghainese: “Stop! If you do not stop, I will shoot!”' },
]
export const ORDER: Beat = {
  lines: [{ who: '', text: 'Seconds later, he gives the order to fire.', tag: 'fact' }],
  choices: [
    { key: '1', label: 'Fire', next: 'fire' },
    { key: '2', label: 'Lower your rifle', next: 'lower' },
  ],
}

export const BHAG_AFTER = (fire: BhagFire): Beat => ({
  lines: [
    { who: '', text: 'When it stops, the crowd is gone from in front of the gate. Hats, a shoe, the students’ leaflets. A few yards from your boots, people lying where they fell.', tag: 'fiction' },
    { who: '', text: 'About four people were killed here, on the spot, and many more were wounded.', tag: 'fact' },
    fire === 'fire'
      ? { who: '', text: 'Your rifle is warm. You do not know where your shot went. Nobody will ever ask you.', tag: 'fiction' }
      : { who: '', text: 'Your rifle is cold. The constable beside you saw you lower it. He says nothing.', tag: 'fiction' },
    { who: '', text: 'By the east pier the student from the rickshaw is sitting against the stone, holding his shoulder. Two of his classmates come for him. Nobody stops them.', tag: 'fiction' },
  ],
  end: true,
})

/** The statement (evening, the charge room): typed in English by the sergeant; the same words whatever you did. */
export const STATEMENT_TEXT = 'STATEMENT OF P.C. 263 BHAG SINGH (SIKH). I was in the line at the gate at about 3.37 p.m. The mob attempted to rush the station. When the order was given I fired one round.'
export const BHAG_STATEMENT = (fire: BhagFire): Beat => ({
  lines: [
    { who: '', text: 'Evening, in the charge room. Sergeant Rowe puts a typed sheet in front of you, and a pen beside it.', tag: 'fiction' },
    { who: 'Sergeant Rowe', text: 'Your statement, Two-six-three. Sign at the bottom.', tag: 'fiction' },
    { who: 'The statement', text: STATEMENT_TEXT, tag: 'fiction' },
    fire === 'fire'
      ? { who: '', text: 'You did not see anyone rush the gate. You saw a student speaking. You read English slowly, but you can read “mob.”', tag: 'fiction' }
      : { who: '', text: 'It says you fired. You read English slowly, but you can read that.', tag: 'fiction' },
  ],
  choices: [
    { key: '1', label: 'Sign it', next: 'sign' },
    { key: '2', label: 'Refuse to sign', next: 'refuse' },
  ],
})
export const BHAG_SIGNED: Record<BhagSign, Beat> = {
  sign: {
    lines: [
      { who: '', text: 'You sign ਭਾਗ ਸਿੰਘ in Gurmukhi, and under it, in the English letters the sergeant spells out for you, BHAG SINGH.', tag: 'fiction' },
      { who: '', text: 'It goes into the file. It is the only account of the afternoon with your name on it, and none of the words are yours.', tag: 'fiction' },
    ],
    end: true,
  },
  refuse: {
    lines: [
      { who: '', text: 'Rowe looks at you for a long time. Then he writes across the bottom of the sheet: Declined to sign. To be charged with disobedience of orders.', tag: 'fiction' },
      { who: '', text: 'The statement goes into the file anyway.', tag: 'fiction' },
    ],
    end: true,
  },
}
