import { useState } from 'react'
import { playable, type CharId, type Playable } from '../lib/content'
import { useGame } from '../lib/store'

export default function Select() {
  const current = useGame((s) => s.charId)
  const start = useGame((s) => s.start)
  // all three lives are first person (#/walk); whose day it is is read from the URL once, so this is a full load
  const enter = (id: CharId) => {
    start(id)
    location.href = id === 'C3' ? '?as=bhag#/walk' : id === 'C1' ? '?as=lyle#/walk' : location.pathname + '#/walk'
  }

  return (
    <main className="page page--wide">
      <p className="eyebrow">Three lives · One afternoon</p>
      <h1>Choose your character</h1>
      <section className="select__context" aria-labelledby="select-context-title">
        <h2 id="select-context-title">Shanghai, 30 May 1925</h2>
        <p>Nanking Road runs through the International Settlement. Foreign ratepayers elect its Municipal Council. Most of its residents are Chinese, but they have no vote.</p>
        <p>Students are distributing handbills. Police are searching rickshaws. Before the afternoon is over, three people on this street will find themselves at Louza Police Station.</p>
        <p>Choose one of them. When the day is over, you can live the same afternoon as one of the other two.</p>
      </section>
      <p className="select__sound">
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9H4z" fill="currentColor" /><path d="M16 8.5a5 5 0 0 1 0 7M18.5 6a8.5 8.5 0 0 1 0 12" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" /></svg>
        <span><b>Turn your sound on.</b> The people you meet and the narrator speak aloud, with subtitles.</span>
      </p>
      <div className="pcards">
        {playable.map((c, i) => (
          <article key={c.id} className={`pcard rise${current === c.id ? ' is-current' : ''}`} style={{ ['--d' as string]: i, ['--accent' as string]: c.accent }}>
            <Portrait c={c} />
            <div className="pcard__body">
              {/* one line on the work, then three rows to compare across the three lives (Jenny: less text, clearer);
                  the legal and civic detail is on each life's own "You are…" page */}
              <p className="pcard__brief">{c.brief}</p>
              <dl className="pcard__facts">
                {/* age, home and years in Shanghai as rows of their own, like the rest (Jenny: not one line of dots) */}
                <div><dt>Age</dt><dd>{c.age}</dd></div>
                <div><dt>From</dt><dd>{c.home}</dd></div>
                <div><dt>In Shanghai</dt><dd>since {c.since}</dd></div>
                <div><dt>Tried by</dt><dd>{c.court}</dd></div>
                <div><dt>Votes</dt><dd className={c.vote === 'None' ? 'is-none' : 'is-yes'}>{c.vote === 'None' ? 'No' : c.vote}</dd></div>
                <div><dt>Today</dt><dd>{c.goal}</dd></div>
              </dl>
              <button className="btn btn--ink btn--block pcard__go" onClick={() => enter(c.id as CharId)}>
                {`Enter as ${c.name.split(' ')[0]}`} →
              </button>
            </div>
          </article>
        ))}
      </div>
      <p className="pcards__credit">Portraits: AI-generated illustrations of composite characters by Nano Banana.</p>

    </main>
  )
}

/** The character's portrait, with name and role over its foot. Until the image exists, a toned plate with the monogram. */
function Portrait({ c }: { c: Playable }) {
  const [missing, setMissing] = useState(false)
  return (
    <figure className={`pcard__portrait${missing ? ' is-missing' : ''}`}>
      {missing ? <span className="pcard__mono" aria-hidden="true">{c.seal}</span>
        : <img src={c.portrait} alt={`Portrait of ${c.name}, ${c.role.toLowerCase()} (illustration)`} onError={() => setMissing(true)} />}
      <figcaption className="pcard__ident">
        <p className="pcard__role">{c.role}</p>
        <h2>{c.name}</h2>
      </figcaption>
    </figure>
  )
}
