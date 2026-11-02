import { characters, type CharId } from '../lib/content'
import { useGame } from '../lib/store'
import Seal from '../ui/Seal'

export default function Select() {
  const completed = useGame((s) => s.completed)
  const current = useGame((s) => s.charId)
  const start = useGame((s) => s.start)
  // Zhou's day is first person (#/walk); the other two lives still run in the older top-down version
  // first person for the lives that have it (Zhou Desheng, Bhag Singh); the merchant still opens the older diorama
  const enter = (id: CharId) => {
    start(id)
    if (id === 'C3') location.href = '?as=bhag#/walk' // a full load: whose day it is is read from the URL once
    else location.href = location.pathname + (id === 'C2' ? '#/walk' : '#/diorama')
  }
  const n = Object.keys(completed).length

  return (
    <main className="page page--wide">
      <p className="eyebrow">Registration</p>
      <h1>Who are you on Nanking Road?</h1>
            <p className="lead">Same street, same afternoon. {n === 0 ? 'Start with anyone.' : n === 1 ? 'You have lived one version of this day. Try another, then compare them.' : 'The ending is unlocked. You can still play the remaining identity.'}</p>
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
              {c.id === 'C2' ? 'Enter in first person' : completed[c.id as CharId] ? 'Live this day again (top-down, older version)' : `Enter as ${c.name?.split(' ')[0]} (top-down, older version)`} →
            </button>
          </article>
        ))}
      </div>
    </main>
  )
}
