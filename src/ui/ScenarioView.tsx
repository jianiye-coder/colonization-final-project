import { useState } from 'react'
import { scenario, type CharId, type StoryNode } from '../lib/content'
import { useGame } from '../lib/store'
import Tag from './Tag'

type Stage = { kind: 'frame' } | { kind: 'node'; id: string } | { kind: 'history' } | { kind: 'aftermath' } | { kind: 'filed'; option: string }

export default function ScenarioView({ who }: { who: CharId }) {
  const path = scenario.paths[who]
  const [stage, setStage] = useState<Stage>({ kind: 'frame' })
  const [records, setRecords] = useState<string[]>([])
  const [peek, setPeek] = useState<string | null>(null)
  const { unlock, complete, close } = useGame.getState()
  const completed = useGame((s) => s.completed)

  const go = (node: StoryNode | undefined, next?: string) => {
    if (node?.record) setRecords((r) => [...r, node.record!])
    if (next) setStage({ kind: 'node', id: next })
    else setStage({ kind: 'history' })
  }

  let body: React.ReactNode
  if (stage.kind === 'frame') {
    body = <>
      <Tag kind={scenario.frame.tag} />
      <p className="doc__p">{scenario.frame.text}</p>
      <button className="btn btn--ink" onClick={() => { unlock(scenario.frame.cards); setStage({ kind: 'node', id: path.start }) }}>Continue →</button>
    </>
  } else if (stage.kind === 'node') {
    const n = path.nodes[stage.id]
    body = <>
      {n.time && <p className="doc__time">{n.time}</p>}
      <Tag kind={n.tag} />
      <p className="doc__p doc__p--big">{n.text}</p>
      {n.choices ? (
        <div className="doc__choices">
          {n.choices.map((c) => c.locked ? (
            <div key={c.label}>
              <button className="opt opt--locked" onClick={() => setPeek(peek === c.label ? null : c.label)}><span className="opt__lock">⊘</span> {c.label}</button>
              {peek === c.label && <p className="opt__why">Not open to you. {c.locked}</p>}
            </div>
          ) : (
            <button key={c.label} className="opt" onClick={() => go(n, c.next)}><span className="opt__lock">→</span> {c.label}</button>
          ))}
        </div>
      ) : (
        <button className="btn btn--ink" onClick={() => go(n, n.end ? undefined : n.next)}>{n.end ? 'What the record shows →' : 'Continue →'}</button>
      )}
    </>
  } else if (stage.kind === 'history') {
    body = <>
      <Tag kind={scenario.history.tag} />
      <p className="doc__p">{scenario.history.text}</p>
      <button className="btn btn--ink" onClick={() => { unlock(scenario.history.cards); setStage({ kind: 'aftermath' }) }}>June 1925 →</button>
    </>
  } else if (stage.kind === 'aftermath') {
    body = <>
      <p className="doc__p">{scenario.aftermath.prompt}</p>
      <div className="doc__choices">
        {scenario.aftermath.options.map((o) => o.for.includes(who) ? (
          <button key={o.id} className="opt" onClick={() => { unlock(o.unlocks); setStage({ kind: 'filed', option: o.id }) }}><span className="opt__lock">→</span> {o.label}</button>
        ) : (
          <div key={o.id}>
            <button className="opt opt--locked" onClick={() => setPeek(peek === o.id ? null : o.id)}><span className="opt__lock">⊘</span> {o.label}</button>
            {peek === o.id && <p className="opt__why">Not open to you. {o.locked[who]}</p>}
          </div>
        ))}
      </div>
      <p className="doc__hint">Tap a locked option to see why it is closed to you.</p>
    </>
  } else {
    const o = scenario.aftermath.options.find((x) => x.id === stage.option)!
    const others = (['C1', 'C2', 'C3'] as CharId[]).filter((c) => c !== who && !completed[c])
    body = <>
      <Tag kind={o.tag} />
      <p className="doc__p">{o.result[who]}</p>
      <div className="filed">
        <p className="filed__h">Filed: your 30 May</p>
        <ul>{records.map((r) => <li key={r}>{r}</li>)}<li>{o.label}.</li></ul>
      </div>
      <div className="doc__actions">
        <button className="btn btn--ink" onClick={() => { complete({ records, aftermath: o.label }); close(); location.hash = '#/select' }}>
          {others.length ? 'Live this day as someone else →' : 'Choose an identity →'}
        </button>
        <button className="btn" onClick={() => { complete({ records, aftermath: o.label }); close(); location.hash = '#/compare' }}>Compare worlds</button>
      </div>
    </>
  }

  return (
    <div className="modal">
      <article className="doc" role="dialog" aria-label={scenario.title}>
        {stage.kind === 'frame' && <button className="x" onClick={close} aria-label="Not yet">×</button>}
        <header className="doc__head">
          <p className="eyebrow">Scenario 01 · {scenario.question}</p>
          <h2>{scenario.title}</h2>
        </header>
        <div key={JSON.stringify(stage)} className="doc__stage">{body}</div>
      </article>
    </div>
  )
}
