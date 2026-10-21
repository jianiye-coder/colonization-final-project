import { useEffect } from 'react'
import { pages, playable } from '../lib/content'
import { useGame } from '../lib/store'
import { ArchiveCard } from '../ui/Archive'

const e = pages.ending

export default function Ending() {
  const completed = useGame((s) => s.completed)
  const unlock = useGame((s) => s.unlock)
  const done = playable.filter((c) => completed[c.id])
  useEffect(() => { if (done.length >= 2) unlock(['A11']) }, [done.length, unlock])
  if (done.length < 2) return (
    <main className="page page--narrow">
      <p className="eyebrow">Locked</p>
      <h1>Live the day at least twice</h1>
      <p className="lead">The ending compares worlds, so you need at least two of them. You have finished {done.length}.</p>
      <a className="btn btn--ink" href="#/select">Choose an identity →</a>
    </main>
  )

  return (
    <main className="page page--narrow ending">
      <p className="eyebrow">Ending · One City, Unequal Worlds</p>
      <h1 className="ending__q">{e.question}</h1>
      <p className="lead">You lived 30 May 1925 as {done.map((c) => c.name).join(' and ')}: the same street, the same few seconds, and {done.length} different courts, chains of command and records.</p>
      {e.body.map((p, i) => <p key={i}>{p}</p>)}
      <ArchiveCard id="A11" />
      <div className="ending__links">
        <a className="btn btn--ink" href="#/essay">Read the essay →</a>
        <a className="btn" href="#/compare">Back to the comparison</a>
        <a className="btn" href="#/sources">Sources</a>
      </div>
    </main>
  )
}
