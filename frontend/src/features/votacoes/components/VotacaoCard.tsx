import { Card } from '@/components/ui'
import { formatarData, texto } from '@/lib/format'
import type { VotacaoResumo } from '../types'
import { VotacaoStatusBadge } from './VotacaoStatusBadge'
import styles from './VotacaoCard.module.css'

export function VotacaoCard({ votacao: v }: { votacao: VotacaoResumo }) {
  return (
    <Card to={`/votacoes/${v.id}`} className={styles.card}>
      <div className={styles.topo}>
        <span className={styles.titulo}>{texto(v.sigla_orgao)} · {formatarData(v.data)}</span>
        <VotacaoStatusBadge aprovacao={v.aprovacao} />
      </div>
      <p className={styles.descricao}>{texto(v.descricao)}</p>
    </Card>
  )
}
