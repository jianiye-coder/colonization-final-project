import { Fragment, useState, type ReactNode } from 'react'
import { ACTS, BHAG_ACTS, BHAG_MEMORY, KEYS, LYLE_ACTS, LYLE_GATE, LYLE_MEMORY, NOON_MEMORY, REAL, RECORDS, type Act, type BhagDay, type Key, type LyleDay, type Noon, type Para } from '../record/records'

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
/** What the others are called from where Bhag Singh stood. */
const BHAG_SEES: Partial<Record<Key, string>> = { zhou: 'The puller from the morning', chen: 'The student from the rickshaw', bhag: 'You', crowd: 'A wall of faces', fire: 'The inspector’s order, and the line', dead: 'Nobody will ever ask you' }
/** …and from where Edward Lyle stood. */
const LYLE_SEES: Partial<Record<Key, string>> = { zhou: 'A puller who ran alongside you in the morning', chen: 'Mr. Chen’s brother. You never asked his name', bhag: 'The rifles you stood behind', lyle: 'You', crowd: 'A crowd that made room for you', fire: 'The order, given a yard in front of you', dead: 'You read the number in the paper' }
/** The other two lives, for the links at the bottom. */
const LIVES = { zhou: { href: location.pathname + '#/walk', label: 'Zhou Desheng, the puller' }, bhag: { href: '?as=bhag#/walk', label: 'Bhag Singh, the constable' }, lyle: { href: '?as=lyle#/walk', label: 'Edward Lyle, the merchant' } } as const
import Tag from '../ui/Tag'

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
  const [wrote, setWrote] = useState<'paper' | 'council' | 'cable'>(mine.lyle?.wrote ?? 'paper')
  const [act, setAct] = useState<Act>(mine.act ?? 'carry')
  const [fire, setFire] = useState<'fire' | 'lower'>(mine.bhag?.fire ?? 'fire')
  const [on, setOn] = useState<Key | null>(isBhag ? 'bhag' : isLyle ? 'lyle' : 'zhou')
  const you = ACTS.find((a) => a.id === act)!
  const bhagDay: BhagDay | null = isBhag ? { ...mine.bhag!, fire } : null
  const lyleDay: LyleDay | null = isLyle ? { ...mine.lyle!, wrote } : null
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
      <p className="lead rec__lead">At 3.37 p.m. you were outside Louza Police Station. Three people who were not there wrote down what happened. Choose what you did, then read what they wrote.</p>

      {isLyle ? <>
        <div className="rec__acts" role="radiogroup" aria-label="What Edward Lyle did that evening">
          <span>That evening, you…</span>
          {LYLE_ACTS.map((a) => (
            <button key={a.id} role="radio" aria-checked={wrote === a.id} className={wrote === a.id ? 'is-on' : ''} onClick={() => setWrote(a.id)}>{a.label}</button>
          ))}
        </div>
        <p className="rec__note">{mine.lyle?.wrote ? <>You chose “{LYLE_ACTS.find((a) => a.id === mine.lyle!.wrote)!.label}”. Try the others: of the three lives, only yours can change what the papers say.</> : 'Choose what Edward Lyle did.'}</p>
        <section className="rec__you">
          <div className="rec__head"><b>What you remember</b><Tag kind="fiction" /></div>
          {mine.lyle?.noon && <p>{LYLE_MEMORY.noon[mine.lyle.noon]}</p>}
          <p>{LYLE_GATE[0]}</p>
          {mine.lyle?.ask && <p>{LYLE_MEMORY.ask[mine.lyle.ask]}</p>}
          <p>{LYLE_GATE[1]}</p>
          {LYLE_ACTS.find((a) => a.id === wrote)!.you.map((p, i) => <p key={wrote + i}>{p}</p>)}
          <p className="rec__none">Edward Lyle’s own account: {wrote === 'paper' ? <><b>a letter in his own words, printed</b> for the people who elect the Council.</> : wrote === 'council' ? <><b>a letter in his own words, filed</b> with the Council, where it can still be found.</> : <><b>a cable about cotton</b>. He could have written anything, anywhere, and been read.</>}</p>
        </section>
      </> : isBhag ? <>
        <div className="rec__acts" role="radiogroup" aria-label="What Bhag Singh did at the order">
          <span>At the order, you…</span>
          {BHAG_ACTS.map((a) => (
            <button key={a.id} role="radio" aria-checked={fire === a.id} className={fire === a.id ? 'is-on' : ''} onClick={() => setFire(a.id)}>{a.label}</button>
          ))}
        </div>
        <p className="rec__note">{mine.bhag?.fire ? <>You chose “{BHAG_ACTS.find((a) => a.id === mine.bhag!.fire)!.label}”. Try the other: see what changes in the records, and what doesn’t.</> : 'Choose what Bhag Singh did.'}</p>
        <section className="rec__you">
          <div className="rec__head"><b>What you remember</b><Tag kind="fiction" /></div>
          {mine.bhag?.noon && <p>{BHAG_MEMORY.noon[mine.bhag.noon]}</p>}
          {BHAG_ACTS.find((a) => a.id === fire)!.you.map((p, i) => <p key={fire + i}>{p}</p>)}
          {mine.bhag?.sign && <p>{BHAG_MEMORY.sign[mine.bhag.sign]}</p>}
          <p className="rec__none">Bhag Singh’s own account: <b>a statement in English that someone else wrote</b>. In Punjabi, he told it only in letters home.</p>
        </section>
      </> : <>
        <div className="rec__acts" role="radiogroup" aria-label="What Zhou did at the gate">
          <span>At the gate, you…</span>
          {ACTS.map((a) => (
            <button key={a.id} role="radio" aria-checked={act === a.id} className={act === a.id ? 'is-on' : ''} onClick={() => setAct(a.id)}>{a.label}</button>
          ))}
        </div>
        <p className="rec__note">{mine.act ? <>You chose “{ACTS.find((a) => a.id === mine.act)!.label}”. Try the others: see what changes in the records, and what doesn’t.</> : 'Play the day on Nanking Road to see your own record, or choose here.'}</p>
        <section className="rec__you">
          <div className="rec__head"><b>What you remember</b><Tag kind="fiction" /></div>
          {mine.noon && <p>{NOON_MEMORY[mine.noon]}</p>}
          {you.you.map((p, i) => <p key={act + i}>{p}</p>)}
          <p className="rec__none">Zhou Desheng’s own account: <b>none</b>. He could not write, and no one came to ask him.</p>
        </section>
      </>}

      <div className="rec__follow">
        <span>Follow someone through the records:</span>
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

      <div className="rec__docs">
        {RECORDS.map((r, i) => (
          <article key={r.id} className={`rec__doc rec__doc--${r.id}`}>
            <div className="rec__head"><b>{r.kind}</b><Tag kind="fiction" /></div>
            <p className="rec__by">{r.author}</p>
            <div className="rec__paper">
              <header className="rec__mast">{r.masthead.map((m, j) => <p key={j}>{m}</p>)}</header>
              {bodies[i].map((p, j) => (
                <Fragment key={act + wrote + fire + j}>
                  <p className={r.id === 'chinese' ? 'rec__zh' : ''}>{marked(p.text, on)}</p>
                  {p.gloss && <p className="rec__gl">{marked(p.gloss, on)}</p>}
                </Fragment>
              ))}
              {r.footer && <p className="rec__sig">{r.footer}</p>}
            </div>
          </article>
        ))}
      </div>
      <p className="rec__disclaim">All three records are composites written for this project in the manner of their kind of document. Neither paper is real, and no real file or issue is quoted.</p>

      <section className="rec__real">
        <h2>Who gets to write history?</h2>
        <p className="lead">The game began with a question about experience: who lives the same afternoon differently? It ends with a question about power. Who writes the afternoon down, in what language, for whom, and whose version gets kept?</p>
        <div className="rec__cards">
          {REAL.map((c) => (
            <section key={c.title} className="rec__card">
              <h3>{c.title}{c.tag !== 'fact' && <> <Tag kind={c.tag} /></>}</h3>
              <p>{c.text}</p>
              {c.source && <p className="rec__src">{c.source}</p>}
            </section>
          ))}
        </div>
        <p className="rec__last">This game is a record too. It was written in English, a century later, by people who were not there. Read it the way you have just read the other three.</p>
        <div className="ending__links">
          {(['zhou', 'bhag', 'lyle'] as const).filter((w) => w !== mine.as).map((w, i) => (
            <a key={w} className={`btn${i === 0 ? ' btn--ink' : ''}`} href={LIVES[w].href}>Live the same afternoon as {LIVES[w].label} →</a>
          ))}
          <a className="btn" href={LIVES[mine.as].href}>Play this day again</a>
          <a className="btn" href="#/sources">Sources</a>
        </div>
      </section>
    </main>
  )
}
