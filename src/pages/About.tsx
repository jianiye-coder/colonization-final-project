import { pages } from '../lib/content'
import Tag from '../ui/Tag'

const a = pages.about

export default function About() {
  return (
    <main className="page page--narrow">
      <p className="eyebrow">About</p>
      <h1>About this project</h1>
      <p className="lead">{a.project}</p>
      <h2>Fact, interpretation, fiction</h2>
      <ul className="taglegend">
        {(Object.entries(a.tags) as [string, string][]).map(([k, v]) => <li key={k}><Tag kind={k} /><span>{v}</span></li>)}
      </ul>
      <h2>Ground rules</h2>
      <ul className="readings">{a.rules.map((r) => <li key={r}>{r}</li>)}</ul>
    </main>
  )
}
