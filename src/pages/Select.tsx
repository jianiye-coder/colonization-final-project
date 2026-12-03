import { characters, type CharId } from '../lib/content'
import { useGame } from '../lib/store'
import Seal from '../ui/Seal'

export default function Select() {
  const completed = useGame((s) => s.completed)
  const current = useGame((s) => s.charId)
  const start = useGame((s) => s.start)
  // all three lives are first person (#/walk); whose day it is is read from the URL once, so this is a full load
  const enter = (id: CharId) => {
    start(id)
    location.href = id === 'C3' ? '?as=bhag#/walk' : id === 'C1' ? '?as=lyle#/walk' : location.pathname + '#/walk'
  }
  const n = Object.keys(completed).length

  return (
    <main className="page page--wide">
      <p className="eyebrow">Three lives · One afternoon</p>
      <h1>Choose your perspective</h1>
      <section className="select__context" aria-labelledby="select-context-title">
        <h2 id="select-context-title">Shanghai, 30 May 1925</h2>
        <p>Nanking Road runs through the International Settlement. Foreign ratepayers elect its Municipal Council. Most of its residents are Chinese, but they have no vote.</p>
        <p>Students are distributing handbills. Police are searching rickshaws. Before the afternoon is over, three people on this street will find themselves at Louza Police Station.</p>
      </section>
      <p className="lead">{n === 0
        ? 'For a first visit, we suggest Edward Lyle, the British merchant. You can begin with any perspective.'
        : n === 1
          ? 'You have lived one version of this day. Choose another perspective to see the same street differently.'
          : 'You have lived multiple versions of this day. Revisit a perspective, or choose another to compare what you see.'}</p>
      <div className="dossiers">
        {characters.map((c, i) => c.locked ? (
          <article key={c.id} className="dossier dossier--locked rise" style={{ ['--d' as string]: i }}>
            <header className="dossier__head"><Seal char={c} dim /><div><p className="dossier__no">File {c.id} · {c.locked}</p><h2>{c.role}</h2><p className="dossier__zh">{c.lockNote ? 'Not yet playable' : ''}</p></div></header>
            <p className="dossier__note">{c.lockNote}</p>
          </article>
        ) : (
          <article key={c.id} className={`dossier rise${current === c.id ? ' is-current' : ''}`} style={{ ['--d' as string]: i }}>
            {completed[c.id as CharId] && <span className="stamp">Filed</span>}
            <header className="dossier__head">
              <Seal char={c} />
              <div><p className="dossier__no">File {c.id} · Composite character</p><h2>{c.role}</h2><p className="dossier__zh">{c.name}, {c.age}</p></div>
            </header>
            <dl className="dossier__fields">
              <dt>From</dt><dd>{c.origin}</dd>
              <dt>Work</dt><dd>{c.work}</dd>
              <dt>Before the law</dt><dd>{c.legal}</dd>
              <dt>In the city</dt><dd>{c.civic}</dd>
            </dl>
            <p className="dossier__q">“{c.question}”</p>
            <button className="btn btn--ink btn--block" onClick={() => enter(c.id as CharId)}>
              {`Enter as ${c.name?.split(' ')[0]}`} →
            </button>
          </article>
        ))}
      </div>
    </main>
  )
}
