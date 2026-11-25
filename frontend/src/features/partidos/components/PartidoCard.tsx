import { Card } from '@/components/ui'
import type { Partido } from '../types'
import styles from './PartidoCard.module.css'

export function PartidoCard({ partido }: { partido: Partido }) {
  return (
    <Card to={`/partidos/${partido.id}`} className={styles.card}>
      {partido.url_logo ? (
        <img className={styles.logo} src={partido.url_logo} alt={`Logo ${partido.sigla}`} loading="lazy" />
      ) : (
        <div className={styles.semLogo} aria-hidden>{partido.sigla}</div>
      )}
      <span className={styles.sigla}>{partido.sigla}</span>
      <span className={styles.nome}>{partido.nome}</span>
    </Card>
  )
}
