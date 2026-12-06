import { useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { playable } from '../lib/content'
import { ACTS, BHAG_MEMORY, KEYS, LYLE_ACTS, LYLE_MEMORY, NOON_MEMORY, REAL, RECORDS, type Act, type BhagDay, type Key, type LyleDay, type Noon, type Para } from '../record/records'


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
    note: 'You could put your own words in front of readers. What the others did was written up by someone else.',
    options: [
      { id: 'paper', label: 'wrote to the Settlement Times', had: 'written to the Settlement Times', result: 'So the foreign paper prints your letter, signed A Ratepayer, with the editor’s note underneath.' },
      { id: 'council', label: 'wrote to the Council', had: 'written to the Council', result: 'So a copy of your letter, asking for an inquiry, is attached to the police file, where it can still be found.' },
      { id: 'cable', label: 'cabled Manchester', result: 'So your words are in none of the three records. The cable said: local disturbance, no cause for concern.' },
    ],
  },
}
/** "So the police file…" reads as a consequence of what you did; after "If you had …:" it is just "The police file…". */
const unSo = (t: string) => t.replace(/^So (\w)/, (_, c: string) => c.toUpperCase())
/** What the statement in the file says, for Bhag's rifle at the order (null: the day ended before it) and his signature. */
const BHAG_RECORD = (fire: 'fire' | 'lower' | null, sign: 'sign' | 'refuse') => sign === 'refuse'
  ? 'The statement goes into the file all the same, saying you fired when the order was given, with a note that P.C. 263 declined to sign it and is to be charged with disobedience.'
  : fire === 'lower' ? 'The statement in the file still says you fired when the order was given.'
    : fire === 'fire' ? 'The statement in the file says you fired when the order was given. That is so; the words are still not yours.'
      : 'The statement in the file says you fired when the order was given.'
/** The opening's second paragraph: Lyle's own letter is in one of the records if he printed or filed it. */
const LEAD2: Record<'paper' | 'council' | 'cable' | 'none', string> = {
  none: 'But none of them is yours. A police sergeant, a foreign reporter and a Chinese newspaper each wrote about the same afternoon from where they stood, for their own readers.',
  cable: 'But none of them is yours. A police sergeant, a foreign reporter and a Chinese newspaper each wrote about the same afternoon from where they stood, for their own readers.',
  paper: 'One of them prints your letter. But the editor decides where it appears, what it sits beside, and what he adds underneath. The other two were written by people who stood elsewhere, for their own readers.',
  council: 'A copy of your letter is attached to one of them, the police file. But the Council’s Secretary filed it there, and who reads it, and when, is not up to you. The other two were written by people who stood elsewhere, for their own readers.',
}
/** "Who is missing from the records": whether the police file names Chen Liang depends on Bhag Singh's notebook at noon. */
const CHEN_NOT_IN_FILE = 'Chen Liang is named in the Chinese paper but not in the police file.'
const CHEN_NAMED = 'Chen Liang is named in the Chinese paper, and in the police file too, because you wrote his name down at noon: there he is a passenger stopped at a checkpoint. A name in the file does not change whose file it is.'
const CHEN_UNNAMED = 'Chen Liang is named in the Chinese paper. The police file keeps only a kind of person, “a student”, “one wounded man”, not Chen Liang himself.'
/** What the others are called from where Bhag Singh stood. */
const BHAG_SEES: Partial<Record<Key, string>> = { zhou: 'The puller from the morning', chen: 'The student from the rickshaw', bhag: 'You', crowd: 'A wall of faces', fire: 'The inspector’s order, and the line', dead: 'Nobody will ever ask you' }
/** …and from where Edward Lyle stood. */
const LYLE_SEES: Partial<Record<Key, string>> = { zhou: 'A puller who ran alongside you in the morning', chen: 'Mr. Chen’s brother. You never asked his name', bhag: 'The rifles you stood behind', lyle: 'You', crowd: 'A crowd that made room for you', fire: 'The order, given a yard in front of you', dead: 'You read the number in the paper' }
/** The other two lives, for the links at the bottom. */
const LIVES = { zhou: { href: location.pathname + '#/walk', label: 'Zhou Desheng, the puller' }, bhag: { href: '?as=bhag#/walk', label: 'Bhag Singh, the constable' }, lyle: { href: '?as=lyle#/walk', label: 'Edward Lyle, the merchant' } } as const
/** The switch-life panel: who each of the other lives is, and what is different about where they stand. */
const SEAT = { zhou: 'C2', bhag: 'C3', lyle: 'C1' } as const
const HOOK = {
  zhou: 'Pull a student and his bundle of handbills down Nanking Road. Whatever you do at the gate, others will decide how to write it down.',
  bhag: 'Stand in the line at the Louza gate when the order comes. Your statement is written for you, in English.',
  lyle: 'Walk through a crowd that makes room for you. That evening, you can send the papers your own account.',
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

/** A torn edge for a cutting (deterministic): a polygon round the box, jittered along the sides given. */
function ragged(seed: number, sides: { t?: number; r?: number; b?: number; l?: number }) {
  let x = seed
  const rnd = () => { x = (x * 16807) % 2147483647; return x / 2147483647 }
  const pts: string[] = []
  const N = 46
  const j = (amt?: number) => (amt ? (rnd() * amt).toFixed(2) : '0')
  for (let k = 0; k <= N; k++) pts.push(`${((k / N) * 100).toFixed(2)}% ${j(sides.t)}%`)
  for (let k = 1; k <= N; k++) pts.push(`calc(100% - ${j(sides.r)}%) ${((k / N) * 100).toFixed(2)}%`)
  for (let k = N - 1; k >= 0; k--) pts.push(`${((k / N) * 100).toFixed(2)}% calc(100% - ${j(sides.b)}%)`)
  for (let k = N - 1; k >= 1; k--) pts.push(`${j(sides.l)}% ${((k / N) * 100).toFixed(2)}%`)
  return `polygon(${pts.join(', ')})`
}
const TORN = { foreign: ragged(19250601, { r: 0.9, b: 0.7 }), chinese: ragged(19250605, { l: 1.1, b: 0.6, t: 0.4 }) }

/** Ink on paper: letterpress (the edges of the type a little rough and spread), typewriter (rough, patchy where the
 * ribbon was dry), pencil (grainy). SVG filters, defined once and used from CSS. */
function PaperFilters() {
  return (
    <svg className="rec__filters" aria-hidden width="0" height="0">
      <filter id="rec-ink" x="-2%" y="-2%" width="104%" height="104%">
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3" result="n" />
        <feDisplacementMap in="SourceGraphic" in2="n" scale="1.1" xChannelSelector="R" yChannelSelector="G" result="d" />
        <feGaussianBlur in="d" stdDeviation="0.18" result="b" />
        <feComponentTransfer in="b"><feFuncA type="linear" slope="1.25" /></feComponentTransfer>
      </filter>
      <filter id="rec-type" x="-2%" y="-2%" width="104%" height="104%">
        <feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="2" seed="7" result="n" />
        <feDisplacementMap in="SourceGraphic" in2="n" scale="1.3" xChannelSelector="R" yChannelSelector="G" result="d" />
        <feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves="2" seed="11" result="patch" />
        <feColorMatrix in="patch" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.6 1.75" result="a" />
        <feComposite in="d" in2="a" operator="in" />
      </filter>
      <filter id="rec-pencil">
        <feTurbulence type="fractalNoise" baseFrequency="1.6" numOctaves="1" seed="5" result="n" />
        <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.2 1.6" result="a" />
        <feComposite in="SourceGraphic" in2="a" operator="in" />
      </filter>
    </svg>
  )
}

/** One record, set as its kind of document (all three are composites; the look only). */
function Doc({ r, paras, hl, k }: { r: (typeof RECORDS)[number]; paras: Para[]; hl: Key | null; k: string }) {
  const body = paras.map((p, j) => <p key={k + j}>{marked(p.text, hl)}</p>)
  if (r.id === 'police') {
    const [org, title, date] = r.masthead
    return (
      <div className="rec__sheet rec__sheet--police">
        <span className="rec__clip" aria-hidden />
        <div className="rec__paper">
          <header className="rec__form">
            <p className="rec__formno">S.M.P. Form No. 14 · Crime Branch</p>
            <p className="rec__formorg">{org}</p>
            <p className="rec__formtitle">{title.split(' · ')[1] ?? title}</p>
            <dl className="rec__fields">
              <div><dt>Station</dt><dd>Louza</dd></div>
              <div><dt>Date</dt><dd>{date}</dd></div>
              <div><dt>File No.</dt><dd>D. 6214/25</dd></div>
            </dl>
          </header>
          <div className="rec__body rec__typed">{body}</div>
          {r.footer && <p className="rec__sig rec__typed">{r.footer}</p>}
          <span className="rec__stamp" aria-hidden><b>Police Headquarters</b>Received<i>31 May 1925</i>Shanghai</span>
          <span className="rec__pencil" aria-hidden>Seen. To C.P. — 31/5</span>
        </div>
      </div>
    )
  }
  if (r.id === 'foreign') {
    const [name, date, head] = r.masthead
    const [hl1, hl2] = head.split(' · ')
    return (
      <div className="rec__sheet rec__sheet--foreign" style={{ '--torn': TORN.foreign } as CSSProperties}>
        <div className="rec__paper">
          <header className="rec__np">
            <div className="rec__ears">
              <span className="rec__ear">Weather<br />Fair and warm; light S.E. winds</span>
              <h3 className="rec__npname">{name.replace(/^THE /, 'The ').replace('SETTLEMENT TIMES', 'Settlement Times')}</h3>
              <span className="rec__ear">Price<br />Ten Cents</span>
            </div>
            <p className="rec__npline"><span>Vol. LXI · No. 18,214</span><span>Shanghai, {date}</span><span>Est. 1864</span></p>
          </header>
          <h4 className="rec__hl1">{hl1}</h4>
          <p className="rec__hl2">{hl2}</p>
          <p className="rec__hl3">Station in Danger of Being Rushed · Mob Led by Students</p>
          <div className="rec__body">{body}</div>
          <div className="rec__ads" aria-label="Advertisements">
            <p><b>Special Meeting of Ratepayers.</b> Town Hall, Tuesday, 2nd June, at 3 p.m. By order, Secretary.</p>
            <p><b>Manchester Piece Goods.</b> Shirtings, drills and greys, ex godown. Lyle, Gresham &amp; Co., Nanking Road.</p>
            <p><b>To Let.</b> Furnished flat, Bubbling Well Road. Apply Box 412, this office.</p>
          </div>
        </div>
      </div>
    )
  }
  // the Chinese daily: set vertically, right to left, as Shanghai papers were in 1925; the English translation under it
  const [name, date, head] = r.masthead
  const [h1, h2] = head.split(' · ')
  return (
    <div className="rec__sheet rec__sheet--chinese" style={{ '--torn': TORN.chinese } as CSSProperties}>
      <div className="rec__paper">
        <div className="rec__zhpage" lang="zh-Hant">
          <header className="rec__zhmast"><b>{name}</b><span>{date}　星期五</span></header>
          <h4 className="rec__zhh1">{h1}</h4>
          <p className="rec__zhh2">{h2}</p>
          <div className="rec__zhbody">{paras.map((p, j) => <p key={k + j}>{marked(p.text, hl)}</p>)}</div>
        </div>
      </div>
      <div className="rec__zhtr">
        <p className="rec__trk">In English</p>
        {paras.filter((p) => p.gloss).map((p, j) => <p key={k + j}>{marked(p.gloss!, hl)}</p>)}
      </div>
    </div>
  )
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
  const bhagFire = mine.bhag?.fire ?? null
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
      <p className="rec__lead2">{LEAD2[isLyle && !ended ? wrote : 'none']} Each keeps what its writer saw and needed to say, and leaves the rest out. Read what each one calls the people at the gate, and who in each one does the shooting.</p>
      <p className="rec__invented">{INVENTED[mine.as]} The people killed that day were not.</p>

      {/* what you did, and so what was written down; beside it, what the other choices would have left.
          A day left before its last choice says so, and the records below are only an example */}
      {ended ? (
        <section className="rec__choice">
          <div className="rec__chosen">
            <p className="rec__kick">You left before the last choice</p>
            <p className="rec__did">You left the day before your last choice.</p>
            <p className="rec__result">The records below are an example. They do not mean you did any of these things.</p>
          </div>
          <aside className="rec__else">
            <p className="rec__kick">What each choice would have left</p>
            {choice.options.map((o) => <p key={o.id}><b>If you had {o.had ?? o.label}:</b> {unSo(o.result)}</p>)}
          </aside>
        </section>
      ) : (
        <section className="rec__choice">
          <div className="rec__chosen">
            <p className="rec__kick">What you did</p>
            {isBhag ? <>
              <p className="rec__did">{bhagFire === 'fire' ? <>At the order, you <b>fired</b>. </> : bhagFire === 'lower' ? <>At the order, you <b>lowered your rifle</b>. </> : null}That evening, you <b>{sign === 'refuse' ? 'refused to sign' : 'signed'}</b> the statement Sergeant Rowe had prepared.</p>
              <p className="rec__kick">The record</p>
              <p className="rec__result">{BHAG_RECORD(bhagFire, sign)}</p>
            </> : <>
              <p className="rec__did">{choice.verb} <b>{chosen.label}</b>.</p>
              <p className="rec__result">{chosen.result}</p>
            </>}
            {choice.note && <p className="rec__note">{choice.note}</p>}
          </div>
          <aside className="rec__else">
            <p className="rec__kick">Had you chosen otherwise</p>
            {choice.options.filter((o) => o.id !== chosen.id).map((o) => (
              <p key={o.id}><b>If you had {o.had ?? o.label}:</b> {isBhag ? BHAG_RECORD(bhagFire, o.id as 'sign' | 'refuse') : unSo(o.result)}</p>
            ))}
          </aside>
        </section>
      )}
      <p className="rec__own">{isLyle
        ? <>Edward Lyle’s own account: {wrote === 'paper' ? <><b>a letter in his own words, printed</b> for the people who elect the Council.</> : wrote === 'council' ? <><b>a letter in his own words, filed</b> with the Council, where it can still be found.</> : <><b>a cable about cotton</b>. He could have sent his letter to the paper or the Council instead.</>}</>
        : isBhag ? <>Bhag Singh’s own account: <b>a statement in English that someone else wrote</b>. In Punjabi, he told it only in letters home.</>
          : <>Zhou Desheng’s own account: <b>none</b>. He could not write, and no one came to ask him.</>}</p>

      <PaperFilters />
      <div className="rec__docs">
        {RECORDS.map((r, i) => (
          <article key={r.id} className={`rec__doc rec__doc--${r.id}`}>
            <div className="rec__head"><b>{r.kind}</b><Tag kind="fiction" /></div>
            <p className="rec__by">{r.author}</p>
            <Doc r={r} paras={bodies[i]} hl={hl} k={act + wrote + sign} />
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
            <p key={c.title}><b>{c.title}.</b> {c.text.replace(CHEN_NOT_IN_FILE, isBhag && mine.bhag?.noon === 'name' ? CHEN_NAMED : CHEN_UNNAMED)}{c.source && <span className="rec__src"> {c.source}.</span>}</p>
          ))}
        </div>
      </section>

      <section className="rec__real rec__after">
        <p className="rec__kick">1943 · Eighteen years later</p>
        <h2>The treaties changed. What would it take to change the city?</h2>
        <div className="rec__reading">
          <p>In January 1943, Britain and the United States signed treaties with China’s Nationalist government relinquishing extraterritorial rights and related privileges. The legal system that had placed their nationals beyond Chinese courts was being dismantled. <a className="rec__src" href="https://history.state.gov/historicaldocuments/frus1942China/d314" target="_blank" rel="noreferrer">Historical source</a></p>
          <p>But this was no simple return to freedom. Japanese forces had occupied Shanghai’s International Settlement since December 1941. Later in 1943, Japan transferred its administration to Wang Jingwei’s collaborationist government. The end of Western legal privilege came while the city remained under occupation.</p>
          <p>On Nanking Road in 1925, your identity shaped who protected you, whose orders you followed, and whether your own words entered the record.</p>
          <p>Ending those legal privileges mattered. What else would have to change for the people on this street to have an equal voice?</p>
          <p className="rec__src">Historical background: Robert Bickers, <i>Out of China: How the Chinese Ended the Era of Western Domination</i> (Allen Lane, 2017).</p>
        </div>
      </section>

      {/* last (Jenny): the other lives, after the real records and the 1943 coda */}
      <section className="rec__next" ref={next}>
        <h2>Play the same afternoon as someone else</h2>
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
    </main>
  )
}
