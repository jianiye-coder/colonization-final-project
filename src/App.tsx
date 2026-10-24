import { useEffect, useState } from 'react'
import { getPlayable } from './lib/content'
import { useGame } from './lib/store'
import { labelLayer } from './lib/nav'
import Game from './game/Game'
import Hud from './ui/Hud'
import Nav from './ui/Nav'
import Landing from './pages/Landing'
import Select from './pages/Select'
import Compare from './pages/Compare'
import Ending from './pages/Ending'
import Record from './pages/Record'
import Essay from './pages/Essay'
import Sources from './pages/Sources'
import About from './pages/About'
import Lineup from './pages/Lineup'
import FaceTest from './pages/FaceTest'
import WalkPage from './walk/WalkPage'

const readRoute = () => window.location.hash.replace(/^#/, '') || '/'

export default function App() {
  const [route, setRoute] = useState(readRoute)
  const charId = useGame((s) => s.charId)
  const character = getPlayable(charId) // only playable identities can enter the street

  useEffect(() => {
    const onHash = () => { setRoute(readRoute()); useGame.getState().close(); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  // '/street' is the first-person street now; the old top-down diorama lives on at '/diorama'
  const r0 = route === '/street' ? '/walk' : route
  const r = r0 === '/diorama' && !character ? '/select' : r0

  if (r === '/diorama' && character) {
    return (
      <div className="app app--street">
        <Game character={character} />
        <div className="wlabels" ref={labelLayer} />
        <Hud character={character} />
      </div>
    )
  }

  const page = (() => {
    switch (r) {
      case '/select': return <Select />
      case '/compare': return <Compare />
      case '/ending': return <Ending />
      case '/record': return <Record />
      case '/essay': return <Essay />
      case '/sources': return <Sources />
      case '/about': return <About />
      case '/lineup': return import.meta.env.DEV ? <Lineup /> : <Landing />
      case '/face': return <FaceTest />
      case '/walk': return <WalkPage />
      default: return <Landing />
    }
  })()

  return <div className={`app app--${r.slice(1) || 'home'}`}>{r !== '/' && !['/lineup', '/face', '/walk'].includes(r) && <Nav route={r} />}{page}</div>
}
