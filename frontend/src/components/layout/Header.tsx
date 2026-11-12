import { useState } from 'react'
import { NavLink } from 'react-router-dom'
import { GlobalSearchBar } from '@/features/busca'
import { icons } from '../ui'
import { Container } from './Container'
import { Logo } from './Logo'
import { NAV_ITEMS } from './navigation'
import styles from './Header.module.css'

export function Header() {
  const [aberto, setAberto] = useState(false)
  const fechar = () => setAberto(false)

  return (
    <header className={styles.header}>
      <Container className={styles.inner}>
        <Logo />
        <nav className={styles.nav} aria-label="Principal">
          {NAV_ITEMS.map((i) => (
            <NavLink key={i.to} to={i.to} end={i.end} className={styles.link}>{i.rotulo}</NavLink>
          ))}
        </nav>
        <GlobalSearchBar className={styles.search} />
        <button className={styles.toggle} aria-label={aberto ? 'Fechar menu' : 'Abrir menu'} aria-expanded={aberto} onClick={() => setAberto((v) => !v)}>
          {aberto ? <icons.X size={26} /> : <icons.Menu size={26} />}
        </button>
      </Container>
      {aberto && (
        <Container className={styles.drawer}>
          <nav aria-label="Menu móvel" style={{ display: 'flex', flexDirection: 'column' }}>
            {NAV_ITEMS.map((i) => (
              <NavLink key={i.to} to={i.to} end={i.end} className={styles.link} onClick={fechar}>{i.rotulo}</NavLink>
            ))}
          </nav>
          <GlobalSearchBar onDone={fechar} />
        </Container>
      )}
    </header>
  )
}
