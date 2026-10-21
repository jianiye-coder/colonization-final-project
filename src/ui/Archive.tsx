import { artifacts, getArtifact, places, playable } from '../lib/content'
import { useGame } from '../lib/store'
import Tag from './Tag'
import Seal from './Seal'

export default function Archive({ tab, card }: { tab: 'cards' | 'places'; card?: string }) {
  const found = useGame((s) => s.cards)
  const open = useGame((s) => s.open)
  const close = useGame((s) => s.close)
  const a = card ? getArtifact(card) : undefined
  const n = Object.keys(found).length

  return (
    <aside className="drawer" role="dialog" aria-label="Archive">
      <button className="x" onClick={close} aria-label="Close (Esc)">×</button>
      <p className="eyebrow">Archive · {n}/{artifacts.length} cards found</p>
      <div className="tabs">
        <button className={tab === 'cards' && !a ? 'is-on' : ''} onClick={() => open({ kind: 'archive', tab: 'cards' })}>Cards</button>
        <button className={tab === 'places' ? 'is-on' : ''} onClick={() => open({ kind: 'archive', tab: 'places' })}>Places</button>
      </div>

      {a ? (
        <ArchiveCard id={a.id} onBack={() => open({ kind: 'archive', tab: 'cards' })} />
      ) : tab === 'cards' ? (
        <div className="cards">
          {artifacts.map((x) => {
            const who = found[x.id]
            return who ? (
              <button key={x.id} className="card" onClick={() => open({ kind: 'archive', tab: 'cards', card: x.id })}>
                <span className="card__no">{x.id} · {x.year}</span>
                <b>{x.title}</b><span className="card__zh">{x.type}</span>
                <span className="card__who">{who.map((c) => <Seal key={c} char={playable.find((p) => p.id === c)!} size={18} />)}</span>
              </button>
            ) : (
              <div key={x.id} className="card card--locked"><span className="card__no">{x.id}</span><b>Not yet found</b><span className="card__hint">{x.hint}</span></div>
            )
          })}
        </div>
      ) : (
        <div className="places">
          {places.map((p) => (
            <section key={p.id} className="place">
              <h3>{p.name}</h3>
              <p className="place__where">{p.inGame ? 'In the street (compressed)' : 'Archive only, not built in 3D'}</p>
              <Tag kind={p.tag} />
              <p>{p.text}</p>
              {p.cards.length > 0 && <p className="place__cards">{p.cards.map((c) => (
                <button key={c} className="linkish" onClick={() => found[c] ? open({ kind: 'archive', tab: 'cards', card: c }) : useGame.getState().unlock([c])}>{c}: {getArtifact(c)?.title}</button>
              ))}</p>}
            </section>
          ))}
        </div>
      )}
    </aside>
  )
}

export function ArchiveCard({ id, onBack }: { id: string; onBack?: () => void }) {
  const a = getArtifact(id)!
  return (
    <article className="acard">
      {onBack && <button className="linkish" onClick={onBack}>← All cards</button>}
      <div className="acard__doc">
        <p className="acard__no">{a.id} · {a.type} · {a.year}</p>
        <h3>{a.title}</h3>
        <Tag kind={a.tag} />
        <p>{a.summary}</p>
      </div>
      <p className="acard__conn"><b>In the game: </b>{a.connection}</p>
      <dl className="acard__cite">
        <dt>Source</dt><dd>{a.source}</dd>
        <dt>Use</dt><dd>{a.license}</dd>
        {a.link && <><dt>Link</dt><dd><a href={a.link} target="_blank" rel="noreferrer">{a.link}</a></dd></>}
      </dl>
    </article>
  )
}
