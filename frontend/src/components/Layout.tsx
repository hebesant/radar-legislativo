import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'

const MENU = [
  { to: '/', rotulo: 'Início', end: true },
  { to: '/proposicoes', rotulo: 'Proposições' },
  { to: '/parlamentares', rotulo: 'Parlamentares' },
  { to: '/votacoes', rotulo: 'Votações' },
]

export function Logo() {
  return (
    <Link to="/" className="logo" aria-label="Radar Legislativo — início">
      <span className="logo-icone" aria-hidden="true">◎</span>
      Radar<span>Legislativo</span>
    </Link>
  )
}

export function Layout() {
  const navigate = useNavigate()
  const [busca, setBusca] = useState('')

  const buscar = (e: FormEvent) => {
    e.preventDefault()
    const q = busca.trim()
    navigate(q ? `/proposicoes?q=${encodeURIComponent(q)}` : '/proposicoes')
  }

  return (
    <div className="site">
      <header className="header">
        <div className="container header-interno">
          <Logo />
          <nav className="menu" aria-label="Principal">
            {MENU.map((m) => (
              <NavLink key={m.to} to={m.to} end={m.end}>{m.rotulo}</NavLink>
            ))}
          </nav>
          <form className="busca-header" role="search" onSubmit={buscar}>
            <input
              type="search"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Buscar proposições…"
              aria-label="Buscar proposições"
            />
            <button type="submit" aria-label="Buscar">Buscar</button>
          </form>
        </div>
      </header>
      <main className="container conteudo">
        <Outlet />
      </main>
      <footer className="footer">
        <div className="container">
          <Logo />
          <p className="muted">
            Projeto de TCC. Dados abertos da Câmara dos Deputados — a base é uma amostra e não representa a cobertura completa.
          </p>
        </div>
      </footer>
    </div>
  )
}
