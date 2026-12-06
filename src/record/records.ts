/**
 * The ending (#/record): one moment at the Louza gate, 30 May 1925, as three records tell it.
 * Every record is a composite written for this project in the register of its kind of document;
 * none quotes a real file or a real issue. Marked spans [[key|text]] are the record's words for
 * a person or an act, so the page can line them up across the records.
 */

export type Act = 'carry' | 'stay' | 'flee'
export type Noon = 'hide' | 'hand' | 'lane'
/** Bhag Singh's day (#/walk?as=bhag): at the corner, at the order, over his statement. */
export type BhagDay = { noon: 'search' | 'wave' | 'name' | null; fire: 'fire' | 'lower' | null; sign: 'sign' | 'refuse' | null }
export const BHAG_ACTS: { id: 'fire' | 'lower'; label: string; you: string[] }[] = [
  { id: 'fire', label: 'Fire', you: [
    'From the gateway the street was a wall of faces, and the student from the rickshaw was at the front of it.',
    'The inspector shouted, and then he gave the order, and you fired with the others. You do not know where your shot went.',
    'Afterwards the student was sitting against the east pier, holding his shoulder. Two of his classmates carried him away.',
  ] },
  { id: 'lower', label: 'Lower your rifle', you: [
    'From the gateway the street was a wall of faces, and the student from the rickshaw was at the front of it.',
    'The inspector shouted, and then he gave the order. You lowered your rifle. Around you the others fired anyway.',
    'Afterwards the student was sitting against the east pier, holding his shoulder. Two of his classmates carried him away.',
  ] },
]
export const BHAG_MEMORY = {
  noon: { search: 'At noon you found his bundle under the cushion and gave it to the sergeant.', wave: 'At noon you saw his bundle under the cushion and waved the rickshaw on.', name: 'At noon you wrote his name in your notebook, in Gurmukhi letters: Chen Liang, Shanghai University.' },
  sign: { sign: 'In the evening you signed a statement in English that said you had fired one round at a mob. None of the words were yours.', refuse: 'In the evening you refused to sign the statement. It went into the file anyway, with a charge against your name.' },
}

/** Edward Lyle's day (#/walk?as=lyle): the handbill at noon, what he asked at the gate, what he wrote that evening. */
export type LyleDay = { noon: 'translate' | 'keep' | 'police' | null; ask: 'boy' | 'speak' | 'inside' | null; wrote: 'paper' | 'council' | 'cable' | null }
/** His afternoon, the same whatever he asked or wrote (the record page puts what he asked between the two). */
export const LYLE_GATE = [
  'In the afternoon the crowd made room for you, and not for Mr. Chen. At the gate the sergeant knew your name.',
  'You watched from behind the rifles. Afterwards the student who had been speaking was sitting against the east pier, holding his shoulder, and Mr. Chen was with him.',
]
export const LYLE_ACTS: { id: 'paper' | 'council' | 'cable'; label: string; you: string[] }[] = [
  { id: 'paper', label: 'Write to the paper', you: ['That evening you wrote to the Settlement Times. On Monday they printed it, signed A Ratepayer, with a note from the editor underneath.'] },
  { id: 'council', label: 'Write to the Council', you: ['That evening you wrote to the Council as a ratepayer and asked for an inquiry. The Secretary acknowledged it in two lines.'] },
  { id: 'cable', label: 'Cable Manchester', you: ['That evening you tore up your letter and cabled Manchester: local disturbance, no cause for concern.'] },
]
export const LYLE_MEMORY = {
  noon: { translate: 'At noon Mr. Chen read you his brother’s handbill in English, word by word. It was about the by-laws you were to vote on.', keep: 'At noon Mr. Chen gave you his brother’s handbill. You put it in a drawer without knowing what it said.', police: 'At noon you sent his brother’s handbill to the police. It named the printer.' },
  ask: { boy: 'At the gate you asked the sergeant to let you take Mr. Chen’s brother home. He said: not now, sir.', speak: 'At the gate you told the sergeant the students were only speaking. He said you had not been there since two.', inside: 'At the gate you asked to be let through, out of the crowd. He walked you in himself.' },
}

/** What you did at noon, as you remember it (only you know; only one record does, and only one way). */
export const NOON_MEMORY: Record<Noon, string> = {
  hide: 'At noon you hid his bundle from the constable at Chekiang Road, and the constable let you go.',
  hand: 'At noon you handed his bundle to the constable at Chekiang Road. He wrote down your number.',
  lane: 'At noon you threw his bundle into a lane before the constable could find it.',
}
export type Key = 'zhou' | 'chen' | 'bhag' | 'lyle' | 'crowd' | 'dead' | 'fire'

export const ACTS: { id: Act; label: string; you: string[] }[] = [
  {
    id: 'carry',
    label: 'Carry Chen Liang out',
    you: [
      'The sound came first. Then the whole street was running, and you were running against it.',
      'Chen Liang was down by the gatepost, holding his shoulder. You lifted him into the seat where his bundle had been that morning, and you pulled.',
      'Someone shouted at you in English. You did not stop. At the Shantung Road Hospital a nurse took him from you. No one asked your name, and you did not give it.',
    ],
  },
  {
    id: 'stay',
    label: 'Stay in the crowd',
    you: [
      'You left the rickshaw at the kerb and stood with the others at the gate. Chen Liang was somewhere ahead of you. You could hear him, then you couldn’t.',
      'When the firing started, the crowd fell back over you. You lost the rickshaw. You did not see who carried him away.',
      'That night the company wanted its rent for a rickshaw you no longer had.',
    ],
  },
  {
    id: 'flee',
    label: 'Pull out with the rickshaw',
    you: [
      'You saw the rifles come up at the gate, and you turned the shafts and pulled out of it. The rickshaw was the only thing of value you had, and it wasn’t even yours.',
      'You heard the volley from Chekiang Road. You did not go back.',
      'Later you heard that the student with the bundle had been hit. You never found out who took him in.',
    ],
  },
]

export type Para = { text: string; gloss?: string } // gloss: English translation of a Chinese line
export type Rec = {
  id: 'police' | 'foreign' | 'chinese'
  kind: string // what sort of record this is, for the card header
  author: string // who wrote it, and how it could be written at all
  masthead: string[]
  body: (act: Act, noon?: Noon | null, bhag?: BhagDay | null, lyle?: LyleDay | null) => Para[]
  footer?: string
}

const police = (act: Act, noon?: Noon | null, bhag?: BhagDay | null, lyle?: LyleDay | null): Para[] => [
  { text: 'Subject: Disturbance outside the Station; firing by Police.' },
  ...(lyle?.noon === 'police' ? [{ text: '11.55 a.m. Information by telephone from [[lyle|Mr. E. Lyle, of Lyle, Gresham & Co. (ratepayer)]]: a seditious handbill in Chinese, naming the Chen-sheng (振聲) Printing Works as printer. Premises to be visited. [[chen|Distributor not identified.]]' }] : []),
  ...(bhag?.noon === 'search' ? [{ text: '12.10 p.m., Chekiang Road. Seditious handbills found under the seat of [[zhou|ricsha licence No. 4127]] by [[bhag|P.C. 263 (Sikh)]]; confiscated by Sergt. Rowe. [[chen|Passenger (student) sent home; name not taken.]]' }] : []),
  ...(bhag?.noon === 'name' ? [{ text: '12.10 p.m., Chekiang Road. [[zhou|Ricsha licence No. 4127]] stopped by [[bhag|P.C. 263 (Sikh)]]. [[chen|Passenger: Chen Liang, student, Shanghai University (in the constable’s notebook).]]' }] : []),
  ...(noon === 'hand' ? [{ text: '12.10 p.m., Chekiang Road. [[zhou|Ricsha licence No. 4127]] stopped; a bundle of seditious handbills surrendered by the coolie. [[chen|Passenger (student) released; name not taken.]]' }] : []),
  { text: 'At about 3.37 p.m. [[crowd|a crowd estimated at 2,000, incited by students,]] pressed upon the Station gate and attempted to enter. Warning was given in Chinese and in English. The crowd did not disperse and [[fire|the order to fire was given]]. The firing lasted some seconds.' },
  ...(lyle ? [{ text: '[[lyle|A European gentleman (Mr. Lyle, ratepayer)]], who had come through the crowd to the gate, ' + (lyle.ask === 'boy' ? 'asked for the release of a student; was informed that nothing could be done, and ' : lyle.ask === 'speak' ? 'expressed the view that the students were merely speaking; ' : '') + 'was conducted inside the gate before the firing.' }] : []),
  { text: 'Rounds expended: 44. Casualties: [[dead|4 Chinese killed on the spot. Wounded sent to Shantung Road Hospital.]]' },
  act === 'carry'
    ? { text: '[[zhou|Ricsha licence No. 4127]] was seen to remove [[chen|one wounded man]] from the scene. The coolie did not stop when called upon. Neither man was detained. [[chen|The wounded man has not been identified.]]' }
    : act === 'stay'
      ? { text: 'Coolies and loafers formed a large part of the crowd. [[zhou|Ricsha licence No. 4127 found overturned at the kerb; licence to be checked.]] [[chen|Wounded: not identified.]]' }
      : { text: 'Ricsha traffic had been cleared from the road before the firing. [[chen|Wounded: not identified.]]' },
  bhag?.sign === 'refuse'
    ? { text: 'Statements attached: P.C. 1182 (Chinese): “I fired when the order was given.” [[bhag|P.C. 263 (Sikh) declined to sign his statement; to be charged with disobedience of orders.]] Statements taken in English by Sergt. Rowe.' }
    : { text: 'Statements attached: [[bhag|P.C. 263 (Sikh)]], P.C. 1182 (Chinese): “I fired when the order was given.” Statements taken in English by Sergt. Rowe.' },
  ...(lyle?.wrote === 'council' ? [{ text: 'Copy of a letter to the Secretary from [[lyle|Mr. E. Lyle, ratepayer,]] requesting an inquiry, attached for the Commissioner’s information.' }] : []),
]

const foreign = (act: Act, _noon?: Noon | null, _bhag?: BhagDay | null, lyle?: LyleDay | null): Para[] => [
  { text: 'On Saturday afternoon [[crowd|a mob of several thousand Chinese, led by students who had for some days been distributing inflammatory literature in the Settlement,]] gathered outside Louza Police Station demanding the release of prisoners arrested earlier for obstruction.' },
  { text: 'Repeated warnings were ignored. With the Station in imminent danger of being rushed, [[fire|the officer in charge gave the order to fire]]. [[bhag|The police]] are understood to have acted with commendable restraint in circumstances of great difficulty. [[dead|Casualties among the rioters are reported as several killed and a number wounded.]]' },
  act === 'carry'
    ? { text: '[[zhou|One coolie]] was seen to bundle [[chen|an injured agitator]] into his ricsha and make off down Nanking Road at speed, the police being too occupied to prevent him.' }
    : act === 'stay'
      ? { text: '[[zhou|The rougher element among the coolie class]], who had joined the students for reasons best known to themselves, showed no inclination to disperse until the firing began.' }
      : { text: '[[zhou|Ricshas and other traffic]] had for the most part cleared the road beforehand.' },
  { text: 'It is to be hoped that firm measures will now be taken against the agitators, whose activities have long been a menace to the peace of the Settlement.' },
  ...(lyle?.wrote === 'paper' ? [{ text: 'CORRESPONDENCE. [[lyle|“A Ratepayer”]] writes: “I was at the gate of Louza Station on Saturday afternoon, and was let through the crowd without difficulty. I saw [[chen|a young man speaking]]. I did not see the Station rushed. ' + (lyle.noon === 'translate' ? 'The students’ handbills, which I have had translated, concern the by-laws to be put to us on Tuesday. ' : '') + 'I believe the ratepayers are owed an inquiry.” [We print our correspondent’s letter as received. The police, by every other account, acted with commendable restraint. — Ed.]' }] : []),
]

const chinese = (act: Act, _noon?: Noon | null, _bhag?: BhagDay | null, lyle?: LyleDay | null): Para[] => [
  { text: '五月三十日午後三時許，上海大學等校學生在南京路演講，聲援顧正紅案，被捕房拘去多人。[[crowd|群眾]]隨至老閘捕房門前，要求釋放。', gloss: 'On 30 May, a little after three in the afternoon, students of Shanghai University and other schools were speaking on Nanking Road in support of the Gu Zhenghong case, and many were taken by the police. [[crowd|The people]] followed them to the gate of Louza Police Station and asked for their release.' },
  ...(lyle ? [{ text: '[[lyle|有西人一名]]，自人叢中直入捕房，[[bhag|巡捕]]為之讓路。', gloss: '[[lyle|A Westerner]] walked through the crowd straight into the station, and [[bhag|the constables]] made way for him.' }] : []),
  { text: '[[fire|捕頭忽令開槍]]，[[bhag|華捕印捕]]齊放排槍，彈如雨下。[[dead|當場倒斃者數人，傷者數十，皆我同胞。]]', gloss: '[[fire|The police chief suddenly ordered them to fire]]. [[bhag|The Chinese and Indian constables]] fired volleys together, and the bullets fell like rain. [[dead|Several fell dead on the spot and dozens were wounded, all of them our compatriots.]]' },
  act === 'carry'
    ? { text: '[[zhou|有一人力車夫，不知姓名]]，冒彈將傷者扶上車，飛奔送往醫院。[[chen|該生名陳良，上海大學學生，傷在左肩]]，現已脫險。', gloss: '[[zhou|A rickshaw puller, name unknown]], braved the bullets to lift a wounded man into his rickshaw and ran with him to hospital. [[chen|The student is Chen Liang, of Shanghai University, wounded in the left shoulder]]; he is now out of danger.' }
    : act === 'stay'
      ? { text: '[[zhou|群眾中多有工人車夫]]，赤手空拳，以身相抗。[[chen|傷者中有上海大學學生陳良，傷在左肩]]，由同學扶送醫院。', gloss: '[[zhou|Among the people were many workers and rickshaw pullers]], bare-handed, standing against the guns with their bodies. [[chen|Among the wounded is Chen Liang, a student of Shanghai University, wounded in the left shoulder]]; his classmates carried him to hospital.' }
      : { text: '[[chen|傷者中有上海大學學生陳良，傷在左肩]]，由同學扶送醫院。', gloss: '[[chen|Among the wounded is Chen Liang, a student of Shanghai University, wounded in the left shoulder]]; his classmates carried him to hospital.' },
  { text: '血流南京路上，凡我國人，誰能忍此。', gloss: 'Blood ran on Nanking Road. Which of our people can bear this?' },
]

export const RECORDS: Rec[] = [
  {
    id: 'police',
    kind: 'Police file',
    author: 'Compiled that evening at police headquarters from the station’s reports and the constables’ statements, for the Commissioner. It goes into the Council’s files and stays there.',
    masthead: ['SHANGHAI MUNICIPAL POLICE', 'LOUZA STATION · REPORT OF OCCURRENCE', '30th May, 1925'],
    body: police,
    footer: '(Sgd.) J. Rowe, Sergt., for Officer i/c',
  },
  {
    id: 'foreign',
    kind: 'Foreign press',
    author: 'Written for the Settlement’s English-language readers, the ratepayers who elect the Council. The reporter was not at the gate; the account comes from the police.',
    masthead: ['THE SETTLEMENT TIMES', 'Monday, 1 June 1925', 'THE NANKING ROAD DISTURBANCE · Police Compelled to Fire'],
    body: foreign,
  },
  {
    id: 'chinese',
    kind: 'Chinese press',
    author: 'One of the new papers founded in the days after the shooting, written for Chinese readers across the city from students who were there and from the hospitals. It names the wounded it can find, and it has a cause.',
    masthead: ['滬聲日報', '民國十四年六月五日', '南京路慘劇 · 英捕開槍 死傷多人'],
    body: chinese,
  },
]

/** How each record names each person: the comparison strip under the documents. */
export const KEYS: { id: Key; label: string; you: string }[] = [
  { id: 'zhou', label: 'Zhou Desheng', you: 'You were there.' },
  { id: 'chen', label: 'Chen Liang', you: 'Chen Liang' },
  { id: 'bhag', label: 'Bhag Singh', you: 'A red turban at the gate' },
  { id: 'lyle', label: 'Edward Lyle', you: 'A foreigner the crowd made room for' },
  { id: 'crowd', label: 'The crowd', you: 'Everyone you knew on the street' },
  { id: 'fire', label: 'Who fired', you: 'The rifles at the gate' },
  { id: 'dead', label: 'The dead', you: 'You did not stop to count' },
]

/** The real records behind the composites (fact) and the frame for reading them (interpretation). */
export const REAL: { title: string; text: string; tag: 'fact' | 'interpretation'; source?: string }[] = [
  {
    title: 'The police file',
    tag: 'fact',
    text: 'The real reports of 30 May were written by the police and kept by the police. Most of the Settlement’s police and Council papers are now in the Shanghai Municipal Archives; part of the police’s Special Branch files went to the American CIA in 1949 and is now in the U.S. National Archives. Historians still depend on them, so the afternoon is still told partly in the police’s own terms.',
    source: 'Shanghai Municipal Archives; Shanghai Municipal Police (Special Branch) Files, Record Group 263, U.S. National Archives',
  },
  {
    title: 'The foreign press',
    tag: 'fact',
    text: 'The Settlement’s English-language dailies, above all the North-China Daily News, were written for the foreign residents who elected the Council. In 1925 they mostly took the Council’s and the police’s side: the crowd at Louza was a mob, and the firing was necessary.',
    source: 'Nicholas R. Clifford, Shanghai, 1925: Urban Nationalism and the Defense of Foreign Privilege (1979)',
  },
  {
    title: 'The Chinese press',
    tag: 'fact',
    text: 'The big Chinese dailies printed in the Settlement were cautious in the first days. New papers were started to tell the story, among them the Hot Blood Daily, edited by Qu Qiubai, from 4 June until it was shut down later that month. They called the shooting a massacre and printed the names of the dead.',
    source: 'Jeffrey N. Wasserstrom, Student Protests in Twentieth-Century China: The View from Shanghai (1991); 熱血日報, June 1925',
  },
  {
    title: 'The inquiry',
    tag: 'fact',
    text: 'In October 1925 three judges, from the United States, Britain and Japan, reviewed the shooting; the Chinese government did not take part. Two found the firing justified. The American judge disagreed. Their findings, like the police file, were written and published in English.',
    source: 'Clifford, Shanghai, 1925',
  },
  {
    title: 'Who is missing from the records',
    tag: 'interpretation',
    text: 'The historian Michel-Rolph Trouillot showed that a person can drop out of history at four points: when nobody writes down what they saw, when no archive keeps it, when historians do not look for it, and when the story is told without them. Zhou Desheng drops out at the first point: he could not write, and nobody asked him. Chen Liang is named in the Chinese paper but not in the police file. Bhag Singh has a statement, but someone else wrote it.',
    source: 'Michel-Rolph Trouillot, Silencing the Past: Power and the Production of History (Beacon Press, 1995)',
  },
  {
    title: 'Who does the shooting',
    tag: 'interpretation',
    text: 'Look at who acts in each record. The police file says “the order to fire was given” and never says who gave it. The foreign paper makes the crowd do things and the police only answer them. The Chinese paper says the police chief gave the order and the constables fired. Bhag Singh is “P.C. 263” in the first, part of “the police” in the second, and one of the “Indian constables” in the third. None of the three is in his own words.',
  },
]
