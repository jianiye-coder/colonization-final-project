import { useEffect, useState } from 'react'

/**
 * The opening (before the street): Shanghai's history in three screens, then the story's context.
 * The course ideas live here as plain statements of how the city worked, not as citations:
 *   screen 1: not a colony, yet ruled from outside (the "semi-colonial", Loomba);
 *             one city divided by law rather than by walls (Fanon's compartmentalised city, re-drawn);
 *   screen 2: what the settlements wanted was labour and trade, not land (where the settler-colonial
 *             comparison breaks, Wolfe / Kauanui);
 *   screen 3: who you are in it, and the frame of the whole game.
 * No labels on screen: the tags stay in the data (for the record and the sources), not in the reading.
 */
type Screen = { kicker: string; title: string; img: string; credit: string; body: { text: string; tag: 'fact' | 'interpretation' | 'fiction' }[] }

/** Whole years since the morning of 30 May 1925 (so the opening never goes stale). */
function yearsAgo(now = new Date()) {
  return now.getFullYear() - 1925 - (now < new Date(now.getFullYear(), 4, 30) ? 1 : 0)
}

const SCREENS: Screen[] = [
  {
    kicker: '1843 – 1925',
    title: 'A city run by people who did not own it',
    img: '/images/intro-bund.jpg',
    credit: 'The Bund, from Shanghai of Today (Kelly & Walsh, 1927). Public domain.',
    body: [
      { text: 'After the First Opium War, the Treaty of Nanking (1842) forced Qing China to open Shanghai to foreign trade. British, American and French settlements grew up beside the old walled city. In 1863 the British and American ones merged into the International Settlement.', tag: 'fact' },
      { text: 'China never gave the land away. On paper, Shanghai was Chinese. But the International Settlement was governed by a Municipal Council elected only by foreign ratepayers. By the 1920s nearly all of its residents were Chinese, and none of them had a vote.', tag: 'fact' },
      { text: 'Foreigners carried their own courts with them (extraterritoriality): a British subject could only be tried by a British court. A Chinese resident charged in the Settlement faced the Mixed Court, which foreign consuls had controlled since 1911. The police who enforced the Council’s rules were British officers commanding Chinese and Sikh constables, many of them recruited in Punjab.', tag: 'fact' },
      { text: 'So this was not a colony, but it was not free either. No wall divided the city. The law did, person by person.', tag: 'interpretation' },
    ],
  },
  {
    kicker: 'May 1925',
    title: 'A worker is killed, and the students come out',
    img: '/images/intro-nanking.jpg',
    credit: 'Nanking Road, from Shanghai of Today (Kelly & Walsh, 1927). Public domain.',
    body: [
      { text: 'The Settlement did not want Chinese land. It wanted Chinese work: the mills, the docks, the shops and the rickshaws that kept the foreign city running.', tag: 'interpretation' },
      { text: 'In the spring of 1925, workers at Japanese-owned cotton mills went on strike. On 15 May, a worker named Gu Zhenghong was shot during a dispute at one of the mills and died of his wounds.', tag: 'fact' },
      { text: 'For two weeks, students spoke about his death on street corners across the city, handing out leaflets. The Settlement police arrested them. On the afternoon of 30 May, the arrests reached Nanking Road.', tag: 'fact' },
    ],
  },
  {
    kicker: `30 May 1925 · morning · ${yearsAgo()} years ago`,
    title: 'You are Zhou Desheng',
    img: '/images/intro-west.jpg',
    credit: 'Nanking Road looking west, from Shanghai of Today (Kelly & Walsh, 1927). Public domain.',
    body: [
      { text: 'You pull a rickshaw on Nanking Road. You came from northern Jiangsu six years ago. The rickshaw isn’t yours: you rent it by the day, and the rent is due tonight whether the fares come or not.', tag: 'fiction' },
      { text: 'Your licence plate was issued by the Municipal Council. You cannot vote for it. If a constable charges you, you will stand before the Mixed Court.', tag: 'fact' },
      { text: 'Later today, you will live this same afternoon again as two other people on this street. You cannot change what happens on 30 May. You can only change what it costs you, and what gets written down.', tag: 'interpretation' },
    ],
  },
]

/** who: the last screen for another life (Bhag Singh); the history screens are the same for everyone. */
export default function Intro({ onDone, who }: { onDone: () => void; who?: { title: string; credit: string; body: Screen['body'] } }) {
  const [i, setI] = useState(0)
  const last = SCREENS.length - 1
  const s = who && i === last ? { ...SCREENS[last], title: who.title, credit: who.credit, body: who.body } : SCREENS[i]
  const next = () => (i < SCREENS.length - 1 ? setI(i + 1) : onDone())
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if (e.repeat) return
      if (e.code === 'Space' || e.code === 'Enter' || e.code === 'ArrowRight') { e.preventDefault(); next() }
      if (e.code === 'ArrowLeft' && i > 0) setI(i - 1)
      if (e.code === 'Escape') onDone()
    }
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  })
  return (
    <div className="intro" key={i}>
      <div className="intro__img" style={{ backgroundImage: `url(${s.img})` }} />
      <div className="intro__panel">
        <p className="intro__kicker">{s.kicker}</p>
        <h1>{s.title}</h1>
        {s.body.map((b, j) => (
          <p key={j} className="intro__p" style={{ animationDelay: `${0.25 + j * 0.35}s` }}>
            {b.text}
          </p>
        ))}
        <div className="intro__nav">
          <span>{SCREENS.map((_, j) => <i key={j} className={j === i ? 'is-on' : ''} />)}</span>
          {i > 0 && <button className="intro__back" onClick={() => setI(i - 1)}>← Back</button>}
          <button className="intro__next" onClick={next}>{i < SCREENS.length - 1 ? 'Continue →' : 'Step onto Nanking Road →'}</button>
          <button className="intro__skip" onClick={onDone}>Skip</button>
        </div>
        <p className="intro__credit">{s.credit}</p>
      </div>
    </div>
  )
}
