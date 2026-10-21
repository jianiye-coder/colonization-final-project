import { pages } from '../lib/content'
import Tag from '../ui/Tag'

const e = pages.essay

export default function Essay() {
  return (
    <main className="page page--narrow">
      <p className="eyebrow">Essay</p>
      <h1>{e.title}</h1>
      <Tag kind="interpretation" />
      {e.sections.map((s) => (
        <section key={s.h} className="essay"><h2>{s.h}</h2><p>{s.body}</p></section>
      ))}
      <section className="essay">
        <h2>Readings</h2>
        <ul className="readings">{e.readings.map((r) => <li key={r}>{r}</li>)}</ul>
      </section>
    </main>
  )
}
