import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './tailwind.generated.css'
import './index.css'
import App from './Workbench.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
