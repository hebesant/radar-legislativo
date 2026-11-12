import { Link } from 'react-router-dom'
import { Container } from './Container'
import { Logo } from './Logo'
import { NAV_ITEMS } from './navigation'
import styles from './Footer.module.css'

export function Footer() {
  return (
    <footer className={styles.footer}>
      <Container className={styles.inner}>
        <div className={styles.brand}>
          <div className={styles.logoBox}><Logo /></div>
          <p>Projeto de TCC. Dados abertos da Câmara dos Deputados. A base é uma amostra e não representa a cobertura completa.</p>
        </div>
        <nav className={styles.nav} aria-label="Rodapé">
          {NAV_ITEMS.map((i) => <Link key={i.to} to={i.to}>{i.rotulo}</Link>)}
        </nav>
      </Container>
    </footer>
  )
}
