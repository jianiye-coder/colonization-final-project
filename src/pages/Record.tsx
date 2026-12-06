import { Fragment, useRef, useState, type ReactNode } from 'react'
import { artifacts, pages, playable } from '../lib/content'
import { ACTS, BHAG_MEMORY, KEYS, LYLE_ACTS, LYLE_MEMORY, NOON_MEMORY, REAL, RECORDS, type Act, type BhagDay, type Key, type LyleDay, type Noon, type Para } from '../record/records'

/** The second closing question (the proposal's): is the end of the legal privilege the end of the colonial city? */
const END = pages.ending
const TREATY = artifacts.find((a) => a.id === 'A11')!

/** What you did in the street (#/walk saves it when the day ends). */
type Played = { as: 'zhou' | 'bhag' | 'lyle'; noon: Noon | null; act: Act | null; bhag: BhagDay | null; lyle: LyleDay | null }
function played(): Played {
  try {
    const s = JSON.parse(localStorage.getItem('ws-story') ?? 'null')
    const act = ACTS.some((a) => a.id === s?.act) ? (s.act as Act) : null
    const noon = typeof s?.noon === 'string' && Object.hasOwn(NOON_MEMORY, s.noon) ? (s.noon as Noon) : null
    const b = s?.bhag
    const bhag: BhagDay | null = s?.as === 'bhag' && b ? {
      noon: typeof b.noon === 'string' && Object.hasOwn(BHAG_MEMORY.noon, b.noon) ? b.noon : null,
      fire: b.fire === 'fire' || b.fire === 'lower' ? b.fire : null,
      sign: typeof b.sign === 'string' && Object.hasOwn(BHAG_MEMORY.sign, b.sign) ? b.sign : null,
    } : null
    const l = s?.lyle
    const lyle: LyleDay | null = s?.as === 'lyle' && l ? {
      noon: typeof l.noon === 'string' && Object.hasOwn(LYLE_MEMORY.noon, l.noon) ? l.noon : null,
      ask: typeof l.ask === 'string' && Object.hasOwn(LYLE_MEMORY.ask, l.ask) ? l.ask : null,
      wrote: LYLE_ACTS.some((a) => a.id === l.wrote) ? l.wrote : null,
    } : null
    return { as: bhag ? 'bhag' : lyle ? 'lyle' : 'zhou', noon, act, bhag, lyle }
  } catch { return { as: 'zhou', noon: null, act: null, bhag: null, lyle: null } }
}
/** The choice that decides what the three records say, for each life: what you did and what it left on paper,
 * and the same for the other options (shown beside it). Bhag Singh's records follow his signature, not his rifle. */
type Choice = { verb: string; note?: string; options: { id: string; label: string; had?: string; result: string }[] } // had: the label after "If you had"
const CHOICES: Record<'zhou' | 'bhag' | 'lyle', Choice> = {
  zhou: {
    verb: 'At the gate, you',
    options: [
      { id: 'carry', label: 'carried Chen Liang out', result: 'So the police file has your licence number taking a wounded man away, the foreign paper has a coolie making off with an agitator, and the Chinese paper has a puller, name unknown, who braved the bullets.' },
      { id: 'stay', label: 'stayed with the crowd', result: 'So the police file counts you among the “coolies and loafers” and notes your overturned rickshaw by its number, the foreign paper calls you “the rougher element”, and the Chinese paper counts you among the workers who stood bare-handed.' },
      { id: 'flee', label: 'pulled out with your rickshaw', result: 'So none of the three records mentions you. The police file and the foreign paper note only that the traffic had cleared the road.' },
    ],
  },
  bhag: {
    verb: 'That evening, you',
    note: 'Whether you fired or lowered your rifle, the statement says the same.',
    options: [
      { id: 'sign', label: 'signed the statement', result: 'So the police file attaches a statement in your name, typed in English by Sergeant Rowe, saying that you fired when the order was given.' },
      { id: 'refuse', label: 'refused to sign', result: 'So the police file notes that P.C. 263 declined to sign his statement and is to be charged with disobedience. The statement goes into the file all the same.' },
    ],
  },
  lyle: {
    verb: 'That evening, you',
    note: 'Of the three lives, only yours can change what the papers say.',
    options: [
      { id: 'paper', label: 'wrote to the Settlement Times', had: 'written to the Settlement Times', result: 'So the foreign paper prints your letter, signed A Ratepayer, with the editor’s note underneath.' },
      { id: 'council', label: 'wrote to the Council', had: 'written to the Council', result: 'So a copy of your letter, asking for an inquiry, is attached to the police file, where it can still be found.' },
      { id: 'cable', label: 'cabled Manchester', result: 'So your words are in none of the three records. The cable said: local disturbance, no cause for concern.' },
    ],
  },
}
/** What the others are called from where Bhag Singh stood. */
const BHAG_SEES: Partial<Record<Key, string>> = { zhou: 'The puller from the morning', chen: 'The student from the rickshaw', bhag: 'You', crowd: 'A wall of faces', fire: 'The inspector’s order, and the line', dead: 'Nobody will ever ask you' }
/** …and from where Edward Lyle stood. */
const LYLE_SEES: Partial<Record<Key, string>> = { zhou: 'A puller who ran alongside you in the morning', chen: 'Mr. Chen’s brother. You never asked his name', bhag: 'The rifles you stood behind', lyle: 'You', crowd: 'A crowd that made room for you', fire: 'The order, given a yard in front of you', dead: 'You read the number in the paper' }
/** The other two lives, for the links at the bottom. */
const LIVES = { zhou: { href: location.pathname + '#/walk', label: 'Zhou Desheng, the puller' }, bhag: { href: '?as=bhag#/walk', label: 'Bhag Singh, the constable' }, lyle: { href: '?as=lyle#/walk', label: 'Edward Lyle, the merchant' } } as const
/** The switch-life panel: who each of the other lives is, and what is different about where they stand. */
const SEAT = { zhou: 'C2', bhag: 'C3', lyle: 'C1' } as const
const HOOK = {
  zhou: 'Pull a student and his bundle of handbills down Nanking Road. Whatever you do at the gate, no record will ever ask your name.',
  bhag: 'Stand in the line at the Louza gate when the order comes. Your statement is written for you, in English.',
  lyle: 'Walk through a crowd that makes room for you. Of the three lives, only yours can change what the papers say.',
} as const
const NEXT = Object.fromEntries((['zhou', 'bhag', 'lyle'] as const).map((w) => {
  const c = playable.find((p) => p.id === SEAT[w])
  return [w, { name: c?.name ?? LIVES[w].label, role: c?.role ?? '', portrait: c?.portrait, hook: HOOK[w] }]
})) as Record<'zhou' | 'bhag' | 'lyle', { name: string; role: string; portrait?: string; hook: string }>
import Tag from '../ui/Tag'
import { INVENTED } from '../walk/Aftermath'

const MARK = /\[\[(\w+)\|(.+?)\]\]/g

/** Render a record's text with its marked spans; the followed key is highlighted. */
function marked(text: string, on: Key | null): ReactNode[] {
  const out: ReactNode[] = []
  let last = 0
  for (const m of text.matchAll(MARK)) {
    out.push(text.slice(last, m.index))
    out.push(<mark key={m.index} className={`rec__m rec__m--${m[1]}${on === m[1] ? ' is-on' : ''}`}>{m[2]}</mark>)
    last = m.index! + m[0].length
  }
  out.push(text.slice(last))
  return out
}

/** Every span a record has for one key (the comparison strip). */
function spans(paras: Para[], key: Key, field: 'text' | 'gloss') {
  return paras.flatMap((p) => [...(p[field] ?? '').matchAll(MARK)].filter((m) => m[1] === key).map((m) => m[2]))
}

/**
 * The ending (#/record): who gets to write history? One moment at the Louza gate, the player's own memory
 * of it, and three records written by people who were not standing there.
 */
export default function Record() {
  const [mine] = useState(played)
  const isBhag = mine.as === 'bhag', isLyle = mine.as === 'lyle'
  // the records follow what you did; a day ended early takes the first option
  const wrote = mine.lyle?.wrote ?? 'paper'
  const act: Act = mine.act ?? 'carry'
  const sign = mine.bhag?.sign ?? 'sign'
  const [on, setOn] = useState<Key | null>(null) // nothing marked until you pick someone to follow
  const hl = on
  const next = useRef<HTMLElement>(null)
  const others = (['zhou', 'bhag', 'lyle'] as const).filter((w) => w !== mine.as)
  const bhagDay: BhagDay | null = isBhag ? { ...mine.bhag!, sign } : null
  const lyleDay: LyleDay | null = isLyle ? { ...mine.lyle!, wrote } : null
  const choice = CHOICES[mine.as]
  const chosenId = isLyle ? wrote : isBhag ? sign : act
  const chosen = choice.options.find((o) => o.id === chosenId) ?? choice.options[0]
  const ended = isLyle ? !mine.lyle?.wrote : isBhag ? !mine.bhag?.sign : !mine.act // left the day before choosing
  // on Bhag Singh's and Edward Lyle's days the puller stayed in the crowd: that is the version of him the records get
  const bodies = RECORDS.map((r) => r.body(isBhag || isLyle ? 'stay' : act, isBhag || isLyle ? null : mine.noon, bhagDay, lyleDay))
  const keys = KEYS.filter((x) => x.id !== 'lyle' || isLyle)
  const k0 = keys.find((x) => x.id === on)
  const sees = isBhag ? BHAG_SEES : isLyle ? LYLE_SEES : null
  const k = k0 && sees ? { ...k0, you: sees[k0.id] ?? k0.you } : k0

  return (
    <main className="page page--wide rec">
      <p className="eyebrow">After · 30 May 1925</p>
      <h1 className="rec__title">Three records of one afternoon</h1>
      <p className="lead rec__lead">What you did today changed what happened at the gate, so it changes what was written down. The three records below follow your choices.</p>
      <p className="rec__lead2">But none of them is yours. A police sergeant, a foreign reporter and a Chinese newspaper each wrote about the same afternoon from where they stood, for their own readers. Each keeps what its writer saw and needed to say, and leaves the rest out. Read what each one calls the people at the gate, and who in each one does the shooting.</p>
      <p className="rec__invented">{INVENTED[mine.as]} The people killed that day were not.</p>

      {/* what you did, and so what was written down; beside it, what the other choices would have left */}
      <section className="rec__choice">
        <div className="rec__chosen">
          <p className="rec__kick">What you did</p>
          <p className="rec__did">{choice.verb} <b>{chosen.label}</b>.{ended && <span className="rec__ended"> (You left the day before choosing; the records take this.)</span>}</p>
          <p className="rec__result">{chosen.result}</p>
          {choice.note && <p className="rec__note">{choice.note}</p>}
        </div>
        <aside className="rec__else">
          <p className="rec__kick">Had you chosen otherwise</p>
          {choice.options.filter((o) => o.id !== chosen.id).map((o) => (
            <p key={o.id}><b>If you had {o.had ?? o.label}:</b> {o.result}</p>
          ))}
        </aside>
      </section>
      <p className="rec__own">{isLyle
        ? <>Edward Lyle’s own account: {wrote === 'paper' ? <><b>a letter in his own words, printed</b> for the people who elect the Council.</> : wrote === 'council' ? <><b>a letter in his own words, filed</b> with the Council, where it can still be found.</> : <><b>a cable about cotton</b>. He could have written anything, anywhere, and been read.</>}</>
        : isBhag ? <>Bhag Singh’s own account: <b>a statement in English that someone else wrote</b>. In Punjabi, he told it only in letters home.</>
          : <>Zhou Desheng’s own account: <b>none</b>. He could not write, and no one came to ask him.</>}</p>

      <div className="rec__docs">
        {RECORDS.map((r, i) => (
          <article key={r.id} className={`rec__doc rec__doc--${r.id}`}>
            <div className="rec__head"><b>{r.kind}</b><Tag kind="fiction" /></div>
            <p className="rec__by">{r.author}</p>
            <div className="rec__paper">
              <header className="rec__mast">{r.masthead.map((m, j) => <p key={j}>{m}</p>)}</header>
              <div className="rec__body">
                {bodies[i].map((p, j) => (
                  <Fragment key={act + wrote + sign + j}>
                    <p className={r.id === 'chinese' ? 'rec__zh' : ''}>{marked(p.text, hl)}</p>
                    {p.gloss && <p className="rec__gl">{marked(p.gloss, hl)}</p>}
                  </Fragment>
                ))}
              </div>
              {r.footer && <p className="rec__sig">{r.footer}</p>}
            </div>
          </article>
        ))}
      </div>
      <p className="rec__disclaim">All three records are composites written for this project in the manner of their kind of document. Neither paper is real, and no real file or issue is quoted.</p>

      <section className="rec__more">
        <h2 className="rec__h">Follow one person through all three records</h2>
        <div className="rec__follow">
          {keys.map((x) => (
            <button key={x.id} className={`rec__chip rec__chip--${x.id}${on === x.id ? ' is-on' : ''}`} aria-pressed={on === x.id} onClick={() => setOn(on === x.id ? null : x.id)}>{x.label}</button>
          ))}
        </div>
        {k && (
          <div className="rec__strip" aria-live="polite">
            <div><p className="rec__who">Your memory</p><p>{k.you}</p></div>
            {RECORDS.map((r, i) => {
              const s = spans(bodies[i], k.id, 'text'), g = r.id === 'chinese' ? spans(bodies[i], k.id, 'gloss') : []
              return (
                <div key={r.id}>
                  <p className="rec__who">{r.kind}</p>
                  {s.length ? s.map((x, j) => <p key={j} className={r.id === 'chinese' ? 'rec__zh' : ''}>{x}{g[j] && <span className="rec__gl">{g[j]}</span>}</p>) : <p className="rec__absent">Not mentioned.</p>}
                </div>
              )
            })}
          </div>
        )}
      </section>

      <section className="rec__next" ref={next}>
        <h2>Now stand somewhere else at 3.37</h2>
        <div className="rec__lives">
          {others.map((w) => {
            const c = NEXT[w]
            return (
              <a key={w} className="rec__life" href={LIVES[w].href}>
                {c.portrait && <img src={c.portrait} alt="" />}
                <span className="rec__lifebody">
                  <small>{c.role}</small>
                  <b>{c.name}</b>
                  <span className="rec__hook">{c.hook}</span>
                  <span className="btn btn--ink">Play this life →</span>
                </span>
              </a>
            )
          })}
        </div>
        <p className="rec__again"><a href={LIVES[mine.as].href}>Play this day again</a></p>
      </section>

      <section className="rec__real">
        <h2>Who gets to write history?</h2>
        <p className="rec__last">This game is a record too. It was written in English, a century later, by people who were not there. Read it the way you have just read the other three.</p>
        {/* an afterword, not a grid of cards: the real records first, then how to read them */}
        <div className="rec__reading">
          <h3 className="rec__h">The real records behind these three</h3>
          {REAL.filter((c) => c.tag === 'fact').map((c) => (
            <p key={c.title}><b>{c.title}.</b> {c.text}{c.source && <span className="rec__src"> {c.source}.</span>}</p>
          ))}
          <h3 className="rec__h">How to read them</h3>
          {REAL.filter((c) => c.tag !== 'fact').map((c) => (
            <p key={c.title}><b>{c.title}.</b> {c.text}{c.source && <span className="rec__src"> {c.source}.</span>}</p>
          ))}
        </div>
      </section>

      <section className="rec__real rec__after">
        <p className="rec__kick">1943 · Eighteen years later</p>
        <h2>{END.question}</h2>
        <div className="rec__reading">
          <h3 className="rec__h">{TREATY.title} <Tag kind="fact" /></h3>
          <p>{TREATY.summary} <span className="rec__src">{TREATY.source}.</span></p>
        </div>
      </section>
    </main>
  )
}
