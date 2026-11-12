import { ExploreSection, Hero, RecentProposicoes, RecentVotacoes, StatsPanel } from './components'
import styles from './HomePage.module.css'

export function HomePage() {
  return (
    <>
      <Hero />
      <div className={styles.colunas}>
        <StatsPanel />
        <RecentProposicoes />
        <RecentVotacoes />
      </div>
      <ExploreSection />
    </>
  )
}
