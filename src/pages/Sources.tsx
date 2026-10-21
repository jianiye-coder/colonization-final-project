import { artifacts, pages, places } from '../lib/content'
import Tag from '../ui/Tag'

const COLLECTIONS = [
  ['Virtual Shanghai', 'https://www.virtualshanghai.net', 'Historical maps, photographs and documents'],
  ['Historical Photographs of China (University of Bristol)', 'https://www.hpcbristol.net', 'Photographs, including the Settlement in the 1920s'],
  ['Shanghai Municipal Archives', 'https://www.archives.sh.cn', 'Municipal records, including those of the Shanghai Municipal Council'],
]

export default function Sources() {
  return (
    <main className="page page--wide">
      <p className="eyebrow">Sources</p>
      <h1>The archive</h1>
      <p className="h-zh">Every archive card, place and reference</p>
      <p className="lead">Every institutional claim in the game links to one of these cards. You can read the whole archive here without playing.</p>
      <div className="tablewrap">
        <table className="ledger">
          <thead><tr><th>No.</th><th>Card</th><th>Year</th><th>Kind</th><th>Source</th><th>Use</th></tr></thead>
          <tbody>
            {artifacts.map((a) => (
              <tr key={a.id}>
                <td>{a.id}</td>
                <td><b>{a.title}</b> <span className="zh">{a.type}</span><details><summary>Read</summary><p>{a.summary}</p></details></td>
                <td>{a.year}</td><td><Tag kind={a.tag} /></td><td>{a.source}</td><td>{a.license}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Places</h2>
      <div className="placegrid">
        {places.map((p) => <section key={p.id} className="place"><h3>{p.name}</h3><p>{p.text}</p></section>)}
      </div>
      <h2>Collections for images and primary documents</h2>
      <ul className="readings">{COLLECTIONS.map(([n, u, d]) => <li key={n}><a href={u} target="_blank" rel="noreferrer"><b>{n}</b></a><p>{d}</p></li>)}</ul>
      <h2>Theory</h2>
      <ul className="readings">{pages.essay.readings.map((r) => <li key={r}>{r}</li>)}</ul>
    </main>
  )
}
