import { Card } from './Card'
import styles from './StatCard.module.css'

interface StatCardProps { valor: string; rotulo: string; detalhe?: string; to?: string }

export function StatCard({ valor, rotulo, detalhe, to }: StatCardProps) {
  return (
    <Card to={to}>
      <div className={styles.stat}>
        <span className={styles.value}>{valor}</span>
        <span className={styles.label}>{rotulo}</span>
        {detalhe && <span className={styles.hint}>{detalhe}</span>}
      </div>
    </Card>
  )
}
