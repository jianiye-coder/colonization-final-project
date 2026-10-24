import { Fragment, useState, type ReactNode } from 'react'
import { ACTS, KEYS, NOON_MEMORY, REAL, RECORDS, type Act, type Key, type Noon, type Para } from '../record/records'

/** What you did in the street (#/walk saves it when the day ends). */
function played(): { noon: Noon | null; act: Act | null } {
  try {
    const s = JSON.parse(localStorage.getItem('ws-story') ?? 'null')
    const act = ACTS.some((a) => a.id === s?.act) ? (s.act as Act) : null
    const noon = s?.noon && s.noon in NOON_MEMORY ? (s.noon as Noon) : null
    return { noon, act }
  } catch { return { noon: null, act: null } }
}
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
  const [act, setAct] = useState<Act>(mine.act ?? 'carry')
  const [on, setOn] = useState<Key | null>('zhou')
  const you = ACTS.find((a) => a.id === act)!
  const bodies = RECORDS.map((r) => r.body(act, mine.noon))
  const k = KEYS.find((x) => x.id === on)

  return (
    <main className="page page--wide rec">
      <p className="eyebrow">After · 30 May 1925</p>
      <h1 className="rec__title">Three records of one afternoon</h1>
      <p className="lead rec__lead">At 3.37 p.m. you were outside Louza Police Station. Three people who were not there wrote down what happened. Choose what you did, then read what they wrote.</p>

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

      <div className="rec__follow">
        <span>Follow someone through the records:</span>
        {KEYS.map((x) => (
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
                <Fragment key={act + j}>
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
          <a className="btn btn--ink" href="#/walk">Back to Nanking Road</a>
          <a className="btn" href="#/sources">Sources</a>
        </div>
      </section>
    </main>
  )
}
