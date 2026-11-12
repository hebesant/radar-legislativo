import { GlobalSearchBar } from '@/features/busca'
import { RadarArt } from './RadarArt'
import styles from './Hero.module.css'

export function Hero() {
  return (
    <section className={styles.hero}>
      <RadarArt className={styles.arte} />
      <div className={styles.conteudo}>
        <h1 className={styles.titulo}>O Legislativo de forma clara e acessível</h1>
        <p className={styles.texto}>Proposições, parlamentares e votações da Câmara dos Deputados reunidos em um só lugar, com dados abertos e linguagem simples.</p>
        <GlobalSearchBar size="lg" />
      </div>
    </section>
  )
}
