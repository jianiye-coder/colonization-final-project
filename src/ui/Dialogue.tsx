import { useState } from 'react'
import { getArtifact, getNpc, type CharId, type DialogueOption } from '../lib/content'
import { useGame } from '../lib/store'
import Tag from './Tag'

export default function Dialogue({ npcId, who }: { npcId: string; who: CharId }) {
  const npc = getNpc(npcId)
  const asked = useGame((s) => s.asked)
  const ask = useGame((s) => s.ask)
  const close = useGame((s) => s.close)
  const open = useGame((s) => s.open)
  const [current, setCurrent] = useState<DialogueOption | null>(null)
  const [peek, setPeek] = useState<string | null>(null)
  if (!npc) return null

  const choose = (o: DialogueOption) => { setCurrent(o); ask(npc.id, o.id, o.unlocks) }

  return (
    <div className="dialogue" role="dialog" aria-label={`Conversation with ${npc.name}`}>
      <button className="x" onClick={close} aria-label="Close (Esc)">×</button>
      <header className="dialogue__head">
        <div>
          <p className="eyebrow">{npc.composite ? 'Composite character' : 'Historical person'} · {npc.role}</p>
          <h2>{npc.name}</h2>
        </div>
        <p className="dialogue__attitude">Towards you: <b>{npc.attitude[who]}</b></p>
      </header>

      <div className="dialogue__body">
        <p className="dialogue__line">{current ? current.reply[who] : npc.greeting[who]}</p>
        <div className="dialogue__meta">
          <Tag kind={current ? current.tag : 'fiction'} />
          {current?.basis && (
            <button className="linkish" onClick={() => open({ kind: 'archive', tab: 'cards', card: current.basis })}>
              Based on {current.basis}: {getArtifact(current.basis)?.title} →
            </button>
          )}
        </div>
      </div>

      <ul className="dialogue__options">
        {npc.options.map((o) => {
          const can = o.for.includes(who)
          const done = asked.includes(`${npc.id}:${o.id}`)
          const reason = o.locked?.[who] ?? o.locked?.default
          if (!can) return (
            <li key={o.id}>
              <button className="opt opt--locked" onClick={() => setPeek(peek === o.id ? null : o.id)} aria-expanded={peek === o.id}>
                <span className="opt__lock">⊘</span> {o.label}
              </button>
              {peek === o.id && <p className="opt__why">Not open to you. {reason}</p>}
            </li>
          )
          return (
            <li key={o.id}>
              <button className={`opt${done ? ' is-done' : ''}${current?.id === o.id ? ' is-on' : ''}`} onClick={() => choose(o)}>
                <span className="opt__lock">{done ? '✓' : '→'}</span> {o.label}
              </button>
            </li>
          )
        })}
      </ul>
      <p className="dialogue__foot">{npc.bio}</p>
    </div>
  )
}
