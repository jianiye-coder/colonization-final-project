import { pages } from '../lib/content'

const p = pages.landing

export default function Landing() {
  return (
    <main className="landing">
      <div className="landing__meta"><span>An interactive history · 1925</span><span>Dossier No. 0530 / SH</span></div>
      <div className="landing__grid">
        <div>
          <p className="eyebrow rise" style={{ ['--d' as string]: 0 }}>Shanghai International Settlement</p>
          <h1 className="rise" style={{ ['--d' as string]: 1 }}>{p.title}</h1>
          <p className="landing__sub rise" style={{ ['--d' as string]: 3 }}>{p.subtitle}</p>
          <p className="landing__lede rise" style={{ ['--d' as string]: 4 }}>{p.lede}</p>
          <div className="landing__cta rise" style={{ ['--d' as string]: 5 }}>
            <a className="btn btn--ink" href={location.pathname + '#/select'}>Choose your perspective →</a>
            <a className="linkish" href="#/sources">or read the sources</a>
          </div>
        </div>
        <figure className="plate rise" style={{ ['--d' as string]: 2 }}>
          <div className="plate__frame"><Skyline /></div>
          <figcaption>Nanking Road, looking east toward the Bund. A stylised drawing, not a photograph.</figcaption>
        </figure>
      </div>
    </main>
  )
}

function Skyline() {
  const blocks: [number, number, number, string?][] = [[0, 60, 70], [62, 44, 96], [108, 72, 150, 'tower'], [182, 50, 84], [234, 40, 104], [276, 64, 92], [342, 46, 120, 'clock'], [390, 74, 150, 'tower'], [466, 56, 88], [524, 76, 104]]
  return (
    <svg viewBox="0 0 600 260" className="plate__svg" aria-hidden="true">
      {blocks.map(([x, w, h, top], i) => (
        <g key={i}>
          <rect x={x} y={200 - h} width={w} height={h} />
          {Array.from({ length: Math.floor(h / 18) }).map((_, r) => <line key={r} className="win" x1={x + 6} x2={x + w - 6} y1={200 - h + 12 + r * 18} y2={200 - h + 12 + r * 18} />)}
          {top === 'tower' && <><rect x={x + 10} y={200 - h - 34} width={22} height={34} /><path d={`M${x + 8} ${200 - h - 34} Q${x + 21} ${200 - h - 56} ${x + 34} ${200 - h - 34}`} /></>}
          {top === 'clock' && <><rect x={x + 10} y={200 - h - 30} width={w - 20} height={30} /><circle cx={x + w / 2} cy={200 - h - 15} r={7} /></>}
        </g>
      ))}
      <line x1="0" x2="600" y1="200" y2="200" />
      <line x1="0" x2="600" y1="214" y2="214" className="win" />
      <g className="tram"><rect x="230" y="176" width="90" height="22" /><rect x="236" y="181" width="78" height="8" className="win" /><line x1="275" y1="176" x2="300" y2="150" /></g>
      <g><circle cx="140" cy="194" r="7" /><line x1="140" y1="194" x2="168" y2="186" /><circle cx="170" cy="182" r="4" /><line x1="170" y1="186" x2="170" y2="200" /></g>
    </svg>
  )
}
