import { useEffect, useState } from 'react'
import { getNpc, npcs, scenario, type Playable } from '../lib/content'
import { STATION, nav } from '../lib/nav'
import { talkedTo, useGame } from '../lib/store'
import Seal from './Seal'
import Dialogue from './Dialogue'
import ScenarioView from './ScenarioView'
import Archive from './Archive'

export default function Hud({ character }: { character: Playable }) {
  const s = useGame()
  const talked = talkedTo(s.asked)
  const nCards = Object.keys(s.cards).length
  const nDone = Object.keys(s.completed).length
  const nearNpc = getNpc(s.nearest)
  const nearStation = useNearStation(15)

  const time = s.phase === 'morning' ? '30 May 1925 · Morning' : s.phase === 'afternoon' ? '30 May 1925 · Mid-afternoon' : '30 May 1925 · Filed'
  const objective = s.phase === 'morning'
    ? `${character.goal} Talk to people on the street (${talked.size}/${npcs.length}).`
    : s.phase === 'afternoon'
      ? 'Something is happening at Louza Police Station. Go there.'
      : 'Your day is on file. Live it as someone else, or compare.'

  return (
    <div className="hud">
      <header className="hud__top">
        <a className="hud__home" href="#/" aria-label="Home">Nanking Road, 30 May 1925</a>
        <div className="hud__who">
          <Seal char={character} size={30} />
          <b>{character.name}</b><span>{character.role}</span>
        </div>
        <span className={`hud__time hud__time--${s.phase}`} key={s.phase}>{time}</span>
        <nav className="hud__btns">
          <button onClick={() => s.open({ kind: 'people' })}>People</button>
          <button onClick={() => s.open({ kind: 'archive', tab: 'cards' })}>Archive <i>{nCards}</i></button>
          <a href="#/select">Switch identity</a>
          <a href="#/compare">Compare {nDone > 0 && <i>{nDone}</i>}</a>
        </nav>
      </header>
      <p className="hud__objective" key={objective}>{objective}</p>

      {s.phase === 'morning' && talked.size >= npcs.length && !s.panel && (
        <div className="hud__event">
          <p>Shouting from the west end of the road. Students are being arrested.</p>
          <button className="btn btn--rust" onClick={() => { s.setPhase('afternoon'); s.toast('Mid-afternoon · Nanking Road') }}>Let the afternoon come →</button>
        </div>
      )}
      {s.phase === 'morning' && talked.size < npcs.length && !s.panel && (
        <button className="hud__skip" onClick={() => s.setPhase('afternoon')}>Skip to the afternoon</button>
      )}
      {s.phase === 'afternoon' && !s.panel && (
        <button className={`hud__skip${nearStation ? '' : ' hud__skip--urgent'}`} onClick={() => s.open({ kind: 'scenario' })}>Go straight to Louza Station →</button>
      )}

      {nearNpc && !s.panel && <div className="hud__prompt"><kbd>E</kbd> Talk to {nearNpc.name}</div>}
      {s.nearest === 'kiosk' && !s.panel && <div className="hud__prompt"><kbd>E</kbd> Open the archive</div>}

      <p className="hud__keys"><kbd>WASD</kbd> / arrows or click to walk · <kbd>E</kbd> interact · <kbd>Esc</kbd> close</p>

      <div className="toasts">{s.toasts.map((t) => <div key={t.id} className="toast">{t.text}</div>)}</div>

      {s.panel?.kind === 'dialogue' && <Dialogue key={s.panel.npc} npcId={s.panel.npc} who={character.id} />}
      {s.panel?.kind === 'scenario' && <ScenarioView who={character.id} />}
      {s.panel?.kind === 'archive' && <Archive tab={s.panel.tab} card={s.panel.card} />}
      {s.panel?.kind === 'people' && (
        <aside className="drawer drawer--small" role="dialog" aria-label="People on the street">
          <button className="x" onClick={s.close} aria-label="Close">×</button>
          <p className="eyebrow">Skip the walking · people on Nanking Road</p>
          {npcs.map((n) => (
            <button key={n.id} className="person" onClick={() => s.open({ kind: 'dialogue', npc: n.id })}>
              <b>{n.name}</b><small>{n.role}</small>{talked.has(n.id) && <em>✓ talked</em>}
            </button>
          ))}
          {s.phase !== 'morning' && <button className="person person--event" onClick={() => s.open({ kind: 'scenario' })}><b>{scenario.title}</b><small>Louza Police Station</small></button>}
        </aside>
      )}
    </div>
  )
}

/** Polls the player position (kept outside React) at 4 Hz. */
function useNearStation(r: number) {
  const [near, setNear] = useState(false)
  useEffect(() => {
    const id = setInterval(() => setNear(Math.hypot(nav.player.x - STATION.x, nav.player.z - STATION.z) < r), 250)
    return () => clearInterval(id)
  }, [r])
  return near
}
