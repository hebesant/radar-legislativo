import { BrowserRouter, useLocation } from 'react-router-dom'
import { useEffect } from 'react'
import { AppRoutes } from './routes'

/** Volta ao topo a cada troca de página. */
function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])
  return null
}

export default function App() {
  return (
    <BrowserRouter>
      <ScrollToTop />
      <AppRoutes />
    </BrowserRouter>
  )
}
