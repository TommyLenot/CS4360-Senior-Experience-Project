import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import AwsStatus from './AwsStatus.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <AwsStatus />
    <App />
  </StrictMode>,
)