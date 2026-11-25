import { Card } from '@/components/ui'
import { texto } from '@/lib/format'
import type { ParlamentarResumo } from '../types'
import styles from './ParlamentarCard.module.css'

export function ParlamentarCard({ parlamentar }: { parlamentar: ParlamentarResumo }) {
  return (
    <Card to={`/parlamentares/${parlamentar.id}`} className={styles.card}>
      {parlamentar.url_foto
        ? <img className={styles.foto} src={parlamentar.url_foto} alt="" loading="lazy" />
        : <div className={styles.semFoto} />}
      <span className={styles.nome}>{texto(parlamentar.nome)}</span>
    </Card>
  )
}
