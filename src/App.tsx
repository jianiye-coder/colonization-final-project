import { useEffect, useState } from 'react'
import Nav from './ui/Nav'
import Landing from './pages/Landing'
import Select from './pages/Select'
import Record from './pages/Record'
import WalkPage from './walk/WalkPage'

const readRoute = () => window.location.hash.replace(/^#/, '') || '/'

export default function App() {
  const [route, setRoute] = useState(readRoute)
  useEffect(() => {
    const onHash = () => { setRoute(readRoute()); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  // '/street' was the old name for the first-person street
  const r = route === '/street' ? '/walk' : route

  const page = (() => {
    switch (r) {
      case '/select': return <Select />
      case '/record': return <Record />
      case '/walk': return <WalkPage />
      default: return <Landing />
    }
  })()

  return <div className={`app app--${r.slice(1) || 'home'}`}>{r !== '/' && r !== '/walk' && <Nav route={r} />}{page}</div>
}
