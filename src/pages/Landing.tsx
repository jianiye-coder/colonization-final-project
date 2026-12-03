import Intro from '../walk/Intro'

/** The site opens on the history screens; their last button leads to the choice of character. */
export default function Landing() {
  const toSelect = () => { location.hash = '#/select' }
  return <Intro part="history" onDone={toSelect} doneLabel="Choose your character →" />
}
