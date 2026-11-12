import { Outlet } from 'react-router-dom'
import { Container } from './Container'
import { Footer } from './Footer'
import { Header } from './Header'
import styles from './MainLayout.module.css'

export function MainLayout() {
  return (
    <div className={styles.site}>
      <Header />
      <main className={styles.main}>
        <Container><Outlet /></Container>
      </main>
      <Footer />
    </div>
  )
}
