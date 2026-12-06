import { useEffect, useState } from 'react'
import { THE_DEAD } from './dead'
import Tag from '../ui/Tag'

/** This session has already been through the photograph and the names of the dead (sessionStorage: a new visit,
 * or the next student at the same computer, starts again with them). */
export const DEAD_SEEN_KEY = 'ws-dead-seen'
export const deadSeen = () => { try { return sessionStorage.getItem(DEAD_SEEN_KEY) === '1' } catch { return false } }
export const markDeadSeen = () => { try { sessionStorage.setItem(DEAD_SEEN_KEY, '1') } catch { /* private mode */ } }

/** Who in the day you played is invented (the line that closes the names of the dead; on the record page). */
export const INVENTED = {
  zhou: 'Zhou Desheng and Chen Liang are invented.',
  bhag: 'Bhag Singh, Sergeant Rowe and Chen Liang are invented.',
  lyle: 'Edward Lyle, his firm, Mr. Chen, Mr. Wu, Sergeant Rowe and Chen Liang are invented.',
} as const

/**
 * After the firing: the photograph, then the real dead, named before any fictional record. At the end of the first
 * day of a session it leads to the record; from the record page (onClose) it can be opened again and closed.
 */
export default function Aftermath({ onClose }: { onClose?: () => void }) {
  const [step, setStep] = useState(0)
  useEffect(() => { const id = setTimeout(() => setStep(1), 9000); return () => clearTimeout(id) }, [])
  useEffect(() => {
    if (!onClose) return
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  }, [onClose])
  return (
    <div className={`walk__after${onClose ? ' walk__after--page' : ''}`} role={onClose ? 'dialog' : undefined} aria-modal={onClose ? true : undefined} aria-label="The dead of 30 May 1925">
      {step === 0 && THE_DEAD.photo && (
        <figure className="walk__photo" onClick={() => setStep(1)}>
          <img src={THE_DEAD.photo.src} alt={THE_DEAD.photo.alt} />
          <figcaption>{THE_DEAD.photo.caption}<span>{THE_DEAD.photo.credit}</span></figcaption>
        </figure>
      )}
      {(step === 1 || !THE_DEAD.photo) && (
        <section className="walk__dead">
          {/* the break between the game and the record (Jenny: say, in form and in content, that this is the real event):
              the street was dark and narrated; this is a sheet of paper, sourced, in the plain voice of a register */}
          <p className="walk__break">The day you have just played is invented: its people, what they said, what you chose. <b>What follows is not.</b></p>
          <article className="walk__sheet">
            <header className="walk__sheethead">
              <p className="walk__sheetk">Historical record <Tag kind="fact" /></p>
              <h2>What happened at the Louza gate</h2>
              <p className="walk__sheetwhen">Saturday, 30 May 1925 · Nanking Road, Shanghai International Settlement</p>
            </header>
            {THE_DEAD.text.map((p, i) => <p key={i} className="walk__deadp" style={{ animationDelay: `${0.3 + i * 0.6}s` }}>{p}</p>)}
            {THE_DEAD.names.length > 0 && <>
              <h3 className="walk__regh">The dead, as named in the standard list</h3>
              <ol className="walk__names">{THE_DEAD.names.map((n) => <li key={n.en}><b>{n.zh}</b> <i>{n.en}</i><span>{n.who}</span></li>)}</ol>
            </>}
            <p className="walk__deadnote">{THE_DEAD.namesNote}</p>
            <p className="walk__deadsrc"><b>Sources.</b> {THE_DEAD.source}</p>
          </article>
          {onClose
            ? <button className="intro__next walk__torecord" onClick={onClose}>Back to the records →</button>
            : <a className="intro__next walk__torecord" href="#/record">Read what was written about that afternoon →</a>}
        </section>
      )}
    </div>
  )
}
