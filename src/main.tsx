import { createRoot } from 'react-dom/client'
import App from './App'
import { GLBoundary } from './ui/GLNotice'
import './styles.css'

createRoot(document.getElementById('root')!).render(<GLBoundary><App /></GLBoundary>)
