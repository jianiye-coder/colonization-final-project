/**
 * After the firing (design v2: "the real dead named before any fictional record"). Facts only, sourced;
 * see docs/research/may30-facts.md for the checking (which list, which figure, where they disagree).
 */
export const THE_DEAD: {
  photo: { src: string; alt: string; caption: string; credit: string } | null
  text: string[]
  names: { zh: string; en: string; who: string }[]
  namesNote: string
  source: string
} = {
  photo: {
    src: '/images/may30-louza-gate.jpg',
    alt: 'Nanking Road outside Louza Police Station on 30 May 1925: a line of Sikh constables by the gate pier, Chinese constables and European officers beside them, the Dong Chong Cycle & Motor Co. shopfront behind.',
    caption: 'Nanking Road outside Louza Police Station after the firing (dated 30 May 1925 by its source). Sikh constables in a line by the gate pier; Chinese constables and European officers beside them; behind them, Dong Chong Cycle & Motor Co.',
    credit: 'Photographer unknown; published 1925, public domain in the United States. Wikimedia Commons, “Photograph of Nanking Road, Shanghai just after the Nanking Road Incident, 30 May 1925”; scan: ullstein bild.',
  },
  text: [
    'At about 3.40 p.m. on 30 May 1925 (3.37 by the police’s own time), on Inspector Edward Everson’s order, Sikh and Chinese constables of the Shanghai Municipal Police fired into the crowd outside Louza Police Station. Everson later testified that he had shouted a warning about ten seconds before; most witnesses heard nothing, or only “stop”. The police counted 44 shots.',
    'Four people were killed on the spot. The counts of the dead differ: the police gave nine, the student union’s list that June eleven, the later standard list thirteen. Most of the wounded were taken to the Shantung Road Hospital.',
    'The standard list names thirteen dead. The three students are remembered with their ages, their schools and memorials. The others, workers and shop assistants, are mostly remembered by a name and a trade, and their names are spelled differently from one list to the next.',
    'In the weeks that followed, strikes, boycotts and protests spread from Shanghai to other cities. They became known as the May Thirtieth Movement.',
  ],
  names: [
    { zh: '何秉彝', en: 'He Bingyi', who: 'student, Shanghai University; died the next day' },
    { zh: '尹景伊', en: 'Yin Jingyi', who: 'student, Tongji University' },
    { zh: '陳虞欽', en: 'Chen Yuqin', who: 'student at the Nanyang school, sixteen or seventeen' },
    { zh: '唐良生', en: 'Tang Liangsheng', who: 'telephone operator' },
    { zh: '石松盛', en: 'Shi Songsheng', who: 'electrician' },
    { zh: '王紀福', en: 'Wang Jifu', who: 'tailor' },
    { zh: '姚順慶', en: 'Yao Shunqing', who: 'lacquer worker' },
    { zh: '談金福', en: 'Tan Jinfu', who: 'shop assistant' },
    { zh: '陳兆長', en: 'Chen Zhaochang', who: 'cook' },
    { zh: '鄔金華', en: 'Wu Jinhua', who: 'fifteen, worked at the New World amusement hall' },
    { zh: '朱和尚', en: 'Zhu Heshang', who: 'sixteen, a servant in foreign employ' },
    { zh: '陳興發', en: 'Chen Xingfa', who: 'rickshaw mechanic' },
    { zh: '徐落逢', en: 'Xu Luofeng', who: 'trader in foreign goods' },
  ],
  namesNote: 'Names as in the later standard list. The 1925 student union list has eleven of them, with some spelled differently.',
  source: 'C. W. Rigby, The May 30 Movement (ANU Press, 1980); Dongfang zazhi (The Eastern Miscellany), special issue on the May Thirtieth Incident (July 1925); Shanghai qingnian zhi (the Shanghai youth gazetteer).',
}
