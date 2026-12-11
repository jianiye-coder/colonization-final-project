import type { Beat } from './scene'
import type { Cue } from './day'

/**
 * Edward Lyle's day (design v2 §1, the merchant; the noon and afternoon as revised in design-v2-review M6):
 * a walk down Nanking Road in the morning to a dealer who won't buy, a handbill against the by-laws he will
 * vote on at noon, a walk through the crowd that makes room for him in the afternoon, a hearing at the gate
 * and no outcome, and in the evening a letter he can send anywhere and have read.
 * Lyle, Mr. Chen, Mr. Wu, Sergeant Rowe and Chen Liang are composites, and Lyle, Gresham & Co. is invented.
 * The inspector is Everson, who appears only in his documented acts and is never named here.
 */
export type LyleNoon = 'translate' | 'keep' | 'police'
export type LyleAsk = 'boy' | 'speak' | 'inside'
export type LyleWrote = 'paper' | 'council' | 'cable'

/** Where things are on Lyle's day (game metres: x east, z south; the south pavement is z 5…8.6). */
export const LYLE_START = { x: 27.5, z: 7.4 } // the door of Lyle, Gresham & Co., by the Chekiang Road corner (compressed)
/** "Across the road a student is handing printed sheets to anyone who will take one": Chen Liang (Mr. Chen's
 * brother, whose name Lyle never asks) on the north pavement by the kerb, turned to the passers-by. */
export const LEAFLETER = { x: -0.6, z: -5.7, yaw: 0.5 }
export const MR_CHEN_DOOR = { x: 26.4, z: 8.15 } // Mr. Chen sees you off at the door
export const WU = { x: -26.6, z: 8.1 } // Mr. Wu's piece-goods shop, at the Louza end of the south pavement
export const ROWE_GATE = { x: -13.3, z: -6.45 } // the sergeant by the east gate pier in the afternoon, on the street side of the line
export const BEHIND_LINE = { x: -16.8, z: -9.8 } // where he puts you: inside the gateway, behind the rifles, in the gap between a Sikh and a Chinese constable
export const ROWE_BEHIND = { x: -15.5, z: -9.5 }
/** "He walks you through the gate himself": in front of the line, through the gap between the fourth Sikh and the
 * first Chinese constable, to BEHIND_LINE (you start wherever you are; the sergeant walks a pace ahead). */
export const ESCORT = [{ x: -16.8, z: -6.9 }, { x: -16.8, z: -8.7 }, { x: -16.8, z: -9.8 }]
export const ROWE_ASK_DIST = 2.6
export const ROWE_HEARS_AT = 18.5 // he is busy until then (and Mr. Chen has had time to translate, and to ask you to ask)
export const ROWE_COMES_AT = 30 // seconds into the afternoon: if you haven't gone to him, he calls you over

export const LYLE_INTRO = {
  title: 'You are Edward Lyle',
  img: '/images/portrait-lyle.jpg', // his portrait from #/select (Jenny: the person, not the street)
  credit: 'Portrait of Edward Lyle (illustration). He is invented.',
  body: [
    // (only what the selection card does not already say: Jenny)
    { text: 'You are a junior partner in Lyle, Gresham & Co. The firm is invented, and so are you.', tag: 'fiction' as const },
    { text: 'Most of the Settlement’s people are Chinese. Many of them pay rates as you do, and none of them has a vote.', tag: 'fact' as const },
    { text: 'On Tuesday, 2 June, the foreign ratepayers are called to a special meeting to vote on new by-laws. Among them is a by-law on printed matter that the Chinese papers and the students have been campaigning against.', tag: 'fact' as const },
  ],
}

/** Morning at the door (timed; Mr. Chen, the comprador's clerk, sees you off). */
export const STROLL_CUES: Cue[] = [
  // where you are and who is talking to you (Jenny: Mr. Chen spoke first and nobody knew who he was, or where)
  { at: 0.5, who: '', text: 'Saturday morning, on the steps of your firm on Nanking Road. Mr. Chen, your clerk, has come down after you with word from the comprador, the Chinese agent who handles the firm’s dealers.' },
  { at: 1.5, who: 'Mr. Chen', text: 'Mr. Lyle, sir. The comprador says the Japanese mills are still shut, and the dealers are holding back their orders. Mr. Wu has not taken his cloth.' },
  // who Mr. Wu is to you (Jenny: the player should know): the firm's biggest customer, and his order is stuck
  { at: 10, who: 'Mr. Chen', text: 'Forty bales of Mr. Wu’s order are still in the godown, sir. He is our biggest dealer. If he will not take his cloth, the smaller ones will wait too.' },
  { at: 19, who: 'Mr. Chen', text: 'The comprador wonders if you would call on Mr. Wu yourself, sir. His shop is down by Louza. A visit from a partner would mean a great deal to him.' },
]
/** Lines that come as you walk west (when you pass x; spaced out so they don't tread on each other). */
/** Lines that come when you walk up to them (Jenny: when Edward comes near, not on a clock): each once, never on top of another
 * line, in whatever order you meet them. Story says what "near" is for each (id). */
export const STROLL_PLACES: (Cue & { id: 'corner' | 'tout' | 'shake' | 'student' | 'louza' })[] = [
  { id: 'corner', at: 0, who: '', text: 'At the Chekiang Road corner a Sikh constable is stopping rickshaws and lifting their seat cushions. He glances at your hat and turns back to the next one.' },
  // the puller the constable waves on comes after you once you have passed him, speaks for himself, then the narrator lets him go
  { id: 'tout', at: 0, who: 'A puller', text: '(trotting alongside with his empty rickshaw) Ricsha, master? Ricsha?' },
  { id: 'shake', at: 0, who: '', text: 'You shake your head without looking, and he drops back.' },
  { id: 'student', at: 0, who: '', text: 'Across the road a student is handing printed sheets to anyone who will take one: a shop boy, a carter, a woman with a basket. He does not offer you one.' },
  { id: 'louza', at: 0, who: '', text: 'Across the road is Louza Police Station, with two constables at the gate. Mr. Wu’s shop is just ahead.' },
]

export const LYLE_BEATS: Record<string, Beat> = {
  wu: {
    lines: [
      { who: 'Mr. Wu', text: 'Mr. Lyle. You came yourself. Please, come in out of the street.', tag: 'fiction' },
      { who: '', text: 'Mr. Wu has bought your firm’s cotton for nine years and sells it to half the cloth shops at this end of Nanking Road. When he holds back, your bales sit in the godown.', tag: 'fiction' },
      { who: '', text: 'He speaks a careful English that he learned clerking for a German house before the war.', tag: 'fiction' },
      { who: 'Mr. Wu', text: 'The Japanese mills are in trouble again. The workers have no wages, so the shops have no buyers, so I have no money for your cloth. When it is settled, I will take it all.', tag: 'fiction' },
      { who: 'Mr. Wu', text: '(he nods at a printed sheet pasted on his shutter) And the students are saying a great deal these days.', tag: 'fiction' },
      { who: '', text: 'The sheet is in Chinese. In thirteen years in Shanghai you have never had to learn to read it: the comprador and Mr. Chen read Chinese for you. Whatever the students are saying, you cannot tell whether it is about you.', tag: 'fiction' },
    ],
    end: true,
  },
  noon: {
    lines: [
      { who: '', text: 'Noon, in your office on the second floor. The window is open on Nanking Road. Mr. Chen brings in the comprador’s figures, and then he does not leave.', tag: 'fiction' },
      { who: 'Mr. Chen', text: 'Sir, may I ask for the afternoon? My younger brother is out with the students. Our mother would like me to find him.', tag: 'fiction' },
      { who: 'Mr. Chen', text: 'He asked me to give you this. He says the foreigners who vote on Tuesday should know what they are voting for.', tag: 'fiction' },
      { who: '', text: 'A printed sheet, the ink still sharp. Columns of characters, and at the foot, in smaller type, what Mr. Chen says is the name of the printer.', tag: 'fiction' },
    ],
    choices: [
      { key: '1', label: 'Ask Mr. Chen to translate it', next: 'translate' },
      { key: '2', label: 'Put it in your drawer', next: 'keep' },
      { key: '3', label: 'Send it to the police: it names the printer', next: 'police' },
    ],
  },
  translate: {
    lines: [
      { who: 'Mr. Chen', text: '(reading slowly, putting it into English as he goes) “On the second of June the foreign ratepayers will vote on new by-laws. Under the printing by-law, no paper or book of ours may be printed without the Council’s licence.”', tag: 'fiction' },
      { who: 'Mr. Chen', text: '“We pay the rates and have no vote. They vote, and we obey. The blood of Gu Zhenghong is not yet dry. Compatriots, rise.”', tag: 'fiction' },
      { who: 'Mr. Chen', text: '(he stops) That is all, sir. The rest is the printer’s name.', tag: 'fiction' },
      { who: '', text: 'He has just read a seditious handbill aloud to his British employer, and you both know what that could cost him. You give him the afternoon.', tag: 'fiction' },
    ],
    end: true,
  },
  keep: {
    lines: [
      { who: '', text: 'You put the sheet in the drawer with the cable forms. You will have it read some other time.', tag: 'fiction' },
      { who: 'Mr. Chen', text: 'Thank you, sir. And the afternoon?', tag: 'fiction' },
      { who: '', text: 'You tell him he may go. He closes the door very quietly behind him.', tag: 'fiction' },
    ],
    end: true,
  },
  police: {
    lines: [
      { who: '', text: 'You lift the telephone and ask for Louza Police Station. A sergeant you know from the Club comes on the line. You read him the printer’s name, letter by letter, as Mr. Chen spells it out for you.', tag: 'fiction' },
      { who: 'Sergeant Rowe', text: '(on the telephone) Consider it done, Mr. Lyle. Very good of you, sir. We’ll have a look at the place this afternoon.', tag: 'fiction' },
      { who: '', text: 'When you put the receiver down, Mr. Chen asks, very politely, whether he may still have the afternoon. You say yes.', tag: 'fiction' },
      { who: '', text: 'You never asked him his brother’s name.', tag: 'fiction' },
    ],
    end: true,
  },
  gate: {
    lines: [
      { who: 'Sergeant Rowe', text: 'Mr. Lyle!', tag: 'fiction' }, // (his hand still stops Mr. Chen; "Not you. Back." cut: Jenny)
      { who: '', text: 'Mr. Chen stops where the sergeant’s hand tells him to. You walk on, and the hand comes down to let you by.', tag: 'fiction' },
    ],
    choices: [
      { key: '1', label: 'Ask him to let you take the speaker home: he is Mr. Chen’s brother', next: 'boy' },
      { key: '2', label: 'Tell him the students are only speaking', next: 'speak' },
      { key: '3', label: 'Ask to be let through, out of the crowd', next: 'inside' },
    ],
  },
  boy: {
    lines: [
      { who: 'Sergeant Rowe', text: 'Not now, sir. Stand back.', tag: 'fiction' },
      { who: '', text: 'He does not ask which boy.', tag: 'fiction' },
      { who: 'Sergeant Rowe', text: 'Behind the line, if you please, sir. It isn’t safe out here.', tag: 'fiction' },
      { who: '', text: 'He walks you through the gate himself, and finds you a place behind the rifles.', tag: 'fiction' },
    ],
    end: true,
  },
  speak: {
    lines: [
      { who: 'Sergeant Rowe', text: 'With respect, sir, you haven’t been here since two. Stand back.', tag: 'fiction' },
      { who: 'Sergeant Rowe', text: 'Behind the line, if you please. It isn’t safe out here.', tag: 'fiction' },
      { who: '', text: 'He walks you through the gate himself, and finds you a place behind the rifles.', tag: 'fiction' },
    ],
    end: true,
  },
  inside: {
    lines: [
      { who: 'Sergeant Rowe', text: 'Of course, sir. Behind the line. This way.', tag: 'fiction' },
      { who: '', text: 'He walks you through the gate himself, and finds you a place behind the rifles.', tag: 'fiction' },
    ],
    end: true,
  },
}

/** The handbill (shown on the desk at noon): period Chinese in columns, read right to left; the printer is invented. */
export const HANDBILL = {
  cols: ['反對工部局提案', '六月二日　納稅西人開會　議決印刷附律', '此律一行　我國人之報章書冊　非經工部局給照　不得印行', '我們納稅而無代表　彼輩議決而我遵行', '顧正紅之血未乾　同胞速起', '上海大學同學啟'],
  printer: '承印　振聲印刷所',
  en: 'Against the Council’s by-laws. On 2 June the foreign ratepayers meet to pass the printing by-law. Once it is law, no paper or book of ours may be printed without the Council’s licence. We pay the rates and have no vote; they vote, and we obey. The blood of Gu Zhenghong is not yet dry. Compatriots, rise. (Students of Shanghai University. Printed by the Zhensheng Printing Works.)',
}

export const LYLE_AFTERNOON_CARD = {
  kicker: '30 May 1925 · afternoon',
  title: 'A little after three',
  text: [
    'From your window you heard it come up the road: whistles, then a crowd. Since two o’clock the police have been arresting student speakers on Nanking Road and taking them into Louza Police Station.',
    'At a quarter past three Mr. Chen is back on the stairs, out of breath. His brother is outside the station with the crowd, and he is speaking. You take your hat and your cane and go with him.',
  ],
}

/** The afternoon, walking to the gate with Mr. Chen (his lines drop out once the sergeant has stopped him). */
export const LYLE_CUES: Cue[] = [
  { at: 2, who: '', text: 'The crowd fills the road outside the station. People look round at you, and step aside. Mr. Chen keeps close behind you, in the gap you leave.' },
  { at: 4.5, who: 'Chen Liang', text: '(in Chinese, to the crowd. You do not understand a word of it.)', talk: true },
  { at: 8.5, who: 'Mr. Chen', text: '(beside you) That is my brother. He says: Gu Zhenghong was a worker, they shot him at the mill, and when we said his name they arrested us for it.' },
  { at: 16, who: 'Chen Liang', text: '(in Chinese, louder. The crowd answers him.)', talk: true },
  { at: 19.5, who: 'Mr. Chen', text: 'They have taken his classmates into the station, and they have come to ask for them back. (quieter) Sir, you could ask. They would listen to you.' },
  { at: 26, who: '', text: 'The crowd takes up the shout: “打倒帝國主義！收回租界！” (Down with imperialism! Take back the Settlement!) You do not understand a word of it.', sfx: 'chant' }, // the shout itself on screen, as on Zhou's day (Jenny); not read by the narrator (voice_lines skips it)
]
export const LYLE_GATE_CUES: Cue[] = [
  { at: 1, who: '', text: 'Between the constables’ shoulders you can see the street: the student at the front of the crowd, and somewhere behind him, Mr. Chen.' },
  { at: 4, who: '', text: 'The inspector shouts something in Chinese. You do not understand it. If he says it in English as well, you do not hear it.' },
]
export const LYLE_ORDER: Cue = { at: 0, who: '', text: 'Seconds later, he gives the order to fire.' }

export const LYLE_AFTER: Beat = {
  lines: [
    { who: '', text: 'When it stops, the crowd has gone from the gate. Hats, a shoe, the students’ leaflets. Beyond the line of police officers, you can see people lying on the street.', tag: 'fiction' },
    { who: '', text: 'Four people were killed here on the spot, and many more were wounded.', tag: 'fact' },
    { who: 'Sergeant Rowe', text: 'You had better go home, Mr. Lyle. I’ll see you out.', tag: 'fiction' },
    { who: '', text: 'He takes you out through the line and along the front of the station, round the people on the ground.', tag: 'fiction' },
    { who: '', text: 'By the east pier the student who was speaking, Mr. Chen’s brother, is sitting against the stone, holding his shoulder. Your clerk, Mr. Chen, is with him and does not look up as you pass.', tag: 'fiction' },
  ],
  end: true,
}

/** The letter he drafts that evening: his own words, in his own language. */
export const LETTER_TEXT = (noon: LyleNoon | null) =>
  'SIR, — I was at the gate of Louza Station on Saturday afternoon, and was let through the crowd without difficulty. I saw a young man speaking. I did not see the Station rushed. ' +
  (noon === 'translate' ? 'The students’ handbills, which I have had translated, concern the by-laws to be put to us on Tuesday. ' : '') +
  'I believe the ratepayers are owed an inquiry. — A RATEPAYER.'
export const CABLE_TEXT = 'LYLEGRESH MANCHESTER. ORDERS HELD PENDING MILL STRIKE. LOCAL DISTURBANCE NO CAUSE FOR CONCERN. LYLE.'

export const LYLE_LETTER = (noon: LyleNoon | null): Beat => ({
  lines: [
    { who: '', text: 'Evening, at your desk. The cable to Manchester is still not sent. Beside it, a sheet of the firm’s paper, and a letter you have started.', tag: 'fiction' },
    { who: 'Your letter', text: LETTER_TEXT(noon), tag: 'fiction' },
    { who: '', text: 'The Settlement Times takes letters for Monday until ten tonight. The Secretary to the Council answers every ratepayer who writes.', tag: 'fiction' },
  ],
  choices: [
    { key: '1', label: 'Send it to the Settlement Times', next: 'paper' },
    { key: '2', label: 'Send it to the Council, as a ratepayer, asking for an inquiry', next: 'council' },
    { key: '3', label: 'Tear it up and send the cable', next: 'cable' },
  ],
})
const QUORUM = { who: '', text: 'On Tuesday, 2 June, too few ratepayers came to the special meeting to make a quorum. No vote was taken, and the printing by-law the handbill had protested was not passed.', tag: 'fact' as const }
export const LYLE_WROTE: Record<LyleWrote, Beat> = {
  paper: {
    lines: [
      { who: '', text: 'The Settlement Times prints it on Monday, under Correspondence, signed A Ratepayer. Underneath, the editor adds a line: the police, by every other account, acted with commendable restraint.', tag: 'fiction' },
      { who: '', text: 'It is read over breakfast by the people who elect the Council.', tag: 'fiction' },
      QUORUM,
    ],
    end: true,
  },
  council: {
    lines: [
      { who: '', text: 'The Secretary to the Council acknowledges your letter in two lines and sends a copy to the Commissioner of Police. It goes into the files.', tag: 'fiction' },
      { who: '', text: 'The Council’s files survived. A century later, a letter like yours can still be found in them.', tag: 'interpretation' },
      QUORUM,
    ],
    end: true,
  },
  cable: {
    lines: [
      { who: 'Your cable', text: CABLE_TEXT, tag: 'fiction' },
      { who: '', text: 'You tear up the letter and drop the pieces in the basket. The cable goes at nine; Manchester will have it before breakfast.', tag: 'fiction' },
      QUORUM,
    ],
    end: true,
  },
}
