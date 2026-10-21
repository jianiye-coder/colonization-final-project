import { compare, playable } from '../lib/content'
import { useGame } from '../lib/store'
import Seal from '../ui/Seal'
import Tag from '../ui/Tag'

export default function Compare() {
  const completed = useGame((s) => s.completed)
  const cards = useGame((s) => s.cards)
  const done = playable.filter((c) => completed[c.id])
  const cardsFor = (id: string) => Object.entries(cards).filter(([, who]) => who.includes(id as never)).length

  return (
    <main className="page page--wide">
      <p className="eyebrow">Archive compare</p>
      <h1>One street, three files</h1>
      <p className="h-zh">The same place, lived and recorded from different positions</p>
      <p className="lead">Each column opens once you have lived the day as that person. {done.length < 2 ? `Finish ${2 - done.length} more to unlock the ending.` : 'The ending is unlocked.'}</p>

      <div className="tablewrap">
        <table className="ledger ledger--compare">
          <thead>
            <tr>
              <th />
              {playable.map((c) => (
                <th key={c.id} className={completed[c.id] ? '' : 'is-locked'}>
                  <Seal char={c} size={28} dim={!completed[c.id]} /> {c.role}<small>{c.name}</small>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr className="row--record">
              <th>Your 30 May</th>
              {playable.map((c) => (
                <td key={c.id}>{completed[c.id]
                  ? <ul>{completed[c.id]!.records.map((r) => <li key={r}>{r}</li>)}<li>{completed[c.id]!.aftermath}.</li></ul>
                  : <a href="#/select" className="locked-cell">Live this day as the {c.role.toLowerCase()} to open this column</a>}</td>
              ))}
            </tr>
            {compare.places.map((row) => (
              <tr key={row.place}><th>{row.place}</th>{playable.map((c) => <td key={c.id}>{completed[c.id] ? row[c.id] : '—'}</td>)}</tr>
            ))}
            {compare.questions.map((row) => (
              <tr key={row.q}><th>{row.q}</th>{playable.map((c) => <td key={c.id}>{completed[c.id] ? row[c.id] : '—'}</td>)}</tr>
            ))}
            <tr><th>Archive cards found</th>{playable.map((c) => <td key={c.id}>{cardsFor(c.id)}</td>)}</tr>
          </tbody>
        </table>
      </div>
      <p className="small"><Tag kind="interpretation" /> These comparisons are the project's reading of the sources on the archive cards.</p>
      {done.length >= 2
        ? <a className="btn btn--ink" href="#/ending">One city, unequal worlds →</a>
        : <a className="btn btn--ink" href="#/select">Choose another identity →</a>}
    </main>
  )
}
