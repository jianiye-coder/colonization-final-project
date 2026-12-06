import { Component, type ReactNode } from 'react'
import { liteHref } from '../lib/webgl'

type Kind = 'none' | 'crash' | 'lost'

/**
 * What a reader sees when the street can't be drawn, instead of a blank page: why, and what to try.
 * none: no WebGL 2 in this browser; crash: something threw while drawing; lost: the graphics card dropped the page.
 */
export function GLNotice({ kind, detail }: { kind: Kind; detail?: string }) {
  const lite = new URLSearchParams(location.search).get('lite') === '1'
  return (
    <div className="glnote" role="alert">
      <div className="glnote__card">
        <p className="glnote__kicker">Nanking Road, 30 May 1925</p>
        {kind === 'none' && <>
          <h1>This browser can't draw the street</h1>
          <p>The walk is drawn in 3D with WebGL&nbsp;2, and this browser didn't let the page use it. Usually one of these fixes it:</p>
          <ul>
            <li>Turn on hardware acceleration. In Chrome or Edge: <i>Settings → System → Use graphics acceleration when available</i>, then relaunch the browser.</li>
            <li>Update the browser, or open the page in a recent Chrome, Edge, Firefox or Safari.</li>
            <li>Open it on the computer itself, not through remote desktop or a virtual machine.</li>
          </ul>
          <p className="glnote__small">To test this browser: <a href="https://get.webgl.org/webgl2/" target="_blank" rel="noreferrer">get.webgl.org/webgl2</a>. If you can see a spinning cube there, reload this page.</p>
        </>}
        {kind === 'crash' && <>
          <h1>The street stopped drawing</h1>
          <p>Something went wrong while drawing the street on this computer. {lite ? 'Try reloading the page.' : 'The lighter version (no shadows or film effects) often works when the full one doesn’t.'}</p>
        </>}
        {kind === 'lost' && <>
          <h1>The graphics card let go of the page</h1>
          <p>The browser stopped drawing the street, usually because the graphics card ran out of memory. {lite ? 'Close other tabs and reload.' : 'The lighter version uses much less.'}</p>
        </>}
        <div className="glnote__nav">
          {kind !== 'none' && !lite && <a className="btn" href={liteHref()}>Open the lighter version</a>}
          <button className="btn" onClick={() => location.reload()}>Reload</button>
          <a className="glnote__home" href="#/select" onClick={() => setTimeout(() => location.reload(), 0)}>← Choose another person</a>
        </div>
        {detail && <p className="glnote__err">{detail}</p>}
      </div>
    </div>
  )
}

/** Catches anything thrown while drawing (R3F passes errors from inside the Canvas up to here) and shows the notice. */
export class GLBoundary extends Component<{ children: ReactNode; kind?: Kind }, { error: Error | null }> {
  state = { error: null as Error | null }
  static getDerivedStateFromError(error: Error) { return { error } }
  componentDidCatch(error: Error) { console.error('[whose-shanghai] the page failed:', error) }
  render() {
    const { error } = this.state
    if (!error) return this.props.children
    const msg = String(error?.message || error)
    return <GLNotice kind={/webgl/i.test(msg) ? 'none' : this.props.kind ?? 'crash'} detail={msg} />
  }
}
