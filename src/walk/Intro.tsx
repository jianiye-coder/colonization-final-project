import { useEffect, useState } from 'react'

/** Shared onboarding: what this experience is, the historical setting, the
 * unequal institutions, the day's crisis, and finally the selected character.
 * Historical claims stay separate from interpretation and fictional lives.
 */
type Screen = {
  kicker: string; title: string; img: string; credit: string
  body: { text: string; tag: 'fact' | 'interpretation' | 'fiction' }[]
  steps?: string[]
}

/** Whole years since the morning of 30 May 1925 (so the opening never goes stale). */
function yearsAgo(now = new Date()) {
  return now.getFullYear() - 1925 - (now < new Date(now.getFullYear(), 4, 30) ? 1 : 0)
}

const SCREENS: Screen[] = [
  {
    kicker: 'Nanking Road, 30 May 1925 · An interactive history',
    title: 'Experience one day in three lives',
    img: '/images/intro-bund.jpg',
    credit: 'The Bund, from Shanghai of Today (Kelly & Walsh, 1927). Public domain.',
    body: [
      { text: 'A first-person story set on Nanking Road, Shanghai, on 30 May 1925. You walk a reconstructed street as a British merchant, a Chinese rickshaw puller or a Sikh police constable.', tag: 'fiction' },
      { text: 'All three live through the same afternoon, but their work and legal status give them different freedoms, duties and risks.', tag: 'interpretation' },
      { text: 'The characters and their choices are fictional. The setting and the police shooting at Louza Police Station are real.', tag: 'interpretation' },
    ],
    steps: [
      'Walk the street. When there is someone to speak to, an E appears over them.',
      'Make choices when your work, safety or loyalties are at stake.',
      'Read how a police file and two newspapers, invented for this game in the style of real ones, wrote up what you did.',
    ],
  },
  {
    kicker: '1842 – 1925 · The setting',
    title: 'The same street, unequal rights',
    img: '/images/intro-west.jpg',
    credit: 'Nanking Road looking west, from Shanghai of Today (Kelly & Walsh, 1927). Public domain.',
    body: [
      { text: 'After the First Opium War, the Treaty of Nanking (1842) opened Shanghai to foreign trade. In 1863 the British and American settlements merged into the International Settlement, where Nanking Road ran. It was still Chinese territory, but foreigners governed it.', tag: 'fact' },
      { text: 'A Municipal Council elected by foreign ratepayers (foreign residents who paid the Settlement’s local taxes, its “rates”, above a set amount) made its rules and ran its police. Chinese residents were the majority and had no vote. A British subject accused of a crime faced a British court; a Chinese resident faced the Mixed Court, then under foreign consular control.', tag: 'fact' },
      { text: 'The police were ranked too: Sikh and Chinese constables served under European officers. In this story, your position decides who can give you orders, who will listen to you and where you can go.', tag: 'interpretation' },
    ],
  },
  {
    kicker: 'May 1925 · The crisis you are entering',
    title: 'A labour dispute reaches Nanking Road',
    img: '/images/intro-nanking.jpg',
    credit: 'Nanking Road, from Shanghai of Today (Kelly & Walsh, 1927). Public domain.',
    body: [
      { text: 'Workers at Japanese-owned cotton mills were on strike. On 15 May, a worker named Gu Zhenghong was shot during a dispute at a mill and died of his wounds. His death helped bring workers and students into protest.', tag: 'fact' },
      { text: 'On 30 May, students spoke on Nanking Road against the killing, against the arrest of other students the week before, and against new Settlement by-laws, among them one on printed matter, that the foreign ratepayers were to vote on at a special meeting on Tuesday, 2 June. From about two o’clock the police arrested the speakers and took them to Louza Police Station. A crowd followed them to the gate, most accounts say to demand their release. At about 3.40 p.m. the police fired into it. The police said the crowd was about to rush the station. That claim was disputed at the time, and still is.', tag: 'fact' },
      { text: 'This experience begins earlier that morning. Your choices cannot prevent the historical shooting. They shape what your character does and what appears in this game’s fictional records of the afternoon.', tag: 'interpretation' },
    ],
  },
  {
    kicker: `30 May 1925 · morning · ${yearsAgo()} years ago`,
    title: 'You are Zhou Desheng',
    img: '/images/portrait-zhou.jpg', // the chosen life's own portrait (as on #/select), not the street
    credit: 'Portrait of Zhou Desheng (illustration). He is invented.',
    body: [
      // (only what the selection card does not already say: Jenny)
      { text: 'You came to Shanghai from northern Jiangsu six years ago, like many of the city’s pullers. Tonight’s rent comes first; whatever is left of the fares is yours. You cannot read the handbills the students give out.', tag: 'fiction' },
      { text: 'Chinese residents paid a large share of the Settlement’s rates, but the Municipal Council that licenses your rickshaw had no Chinese members until 1928.', tag: 'fact' },
      { text: 'When this day is over, you can live the same afternoon as one of the other two. What happens on 30 May will not change. What you choose changes what it costs you, and how it is written down.', tag: 'interpretation' },
    ],
  },
]

/** part: 'history' is the site's opening (screens before the choice of character),
 * 'character' is the chosen life just before the street. who: the character screen for
 * another life (Lyle, Bhag Singh); the history screens are the same for everyone. */
export default function Intro({ onDone, who, part = 'all', doneLabel }: {
  onDone: () => void; who?: { title: string; credit: string; img?: string; body: Screen['body'] }
  part?: 'all' | 'history' | 'character'; doneLabel?: string
}) {
  const [i, setI] = useState(0)
  const charScreen = SCREENS[SCREENS.length - 1]
  const list = part === 'history' ? SCREENS.slice(0, -1) : part === 'character' ? [charScreen] : SCREENS
  const isChar = list[i] === charScreen
  const s = who && isChar ? { ...charScreen, title: who.title, credit: who.credit, img: who.img ?? charScreen.img, body: who.body } : list[i]
  const end = i === list.length - 1
  const next = () => (end ? onDone() : setI(i + 1))
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if (e.repeat) return
      if (e.target instanceof HTMLElement && e.target.closest('button, a, input, textarea, select')) return
      if (e.code === 'Space' || e.code === 'Enter' || e.code === 'ArrowRight') { e.preventDefault(); next() }
      if (e.code === 'ArrowLeft' && i > 0) setI(i - 1)
      if (e.code === 'Escape') onDone()
    }
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  })
  return (
    <div className={`intro${part === 'history' ? ' intro--page' : ''}`} key={i}>
      <div className={`intro__img${isChar ? ' intro__img--portrait' : ''}`} style={{ backgroundImage: `url(${s.img})` }} />
      <div className="intro__panel">
        <p className="intro__kicker">{s.kicker}</p>
        <h1>{s.title}</h1>
        {s.body.map((b, j) => (
          <p key={j} className="intro__p" style={{ animationDelay: `${0.25 + j * 0.35}s` }}>
            {b.text}
          </p>
        ))}
        {s.steps && <section className="intro__guide" aria-labelledby="intro-guide-title">
          <h2 id="intro-guide-title">What you will do</h2>
          <ol>{s.steps.map((step) => <li key={step}>{step}</li>)}</ol>
        </section>}
        <div className="intro__nav">
          <span aria-label={`Introduction: page ${i + 1} of ${list.length}`}>{list.length > 1 && list.map((_, j) => <i key={j} className={j === i ? 'is-on' : ''} aria-hidden="true" />)}</span>
          {i > 0 && <button className="intro__back" onClick={() => setI(i - 1)}>← Back</button>}
          <button className="intro__next" onClick={next}>{!end ? 'Continue →' : doneLabel ?? 'Start your day →'}</button>
          {!end && <button className="intro__skip" onClick={onDone}>Skip</button>}
        </div>
        <p className="intro__credit">{s.credit}</p>
      </div>
    </div>
  )
}
