import { Card } from '@/components/ui'
import { dataDaFonte, formatarData, texto } from '@/lib/format'
import { rotuloProposicao } from '../situacao'
import type { ProposicaoResumo } from '../types'
import { SituacaoBadge } from './SituacaoBadge'
import styles from './ProposicaoCard.module.css'

export function ProposicaoCard({ proposicao: p }: { proposicao: ProposicaoResumo }) {
  return (
    <Card to={`/proposicoes/${p.id}`} className={styles.card}>
      <div className={styles.topo}>
        <span className={styles.titulo}>{rotuloProposicao(p)}</span>
        <SituacaoBadge descricao={p.descricao_situacao} />
      </div>
      <p className={styles.ementa}>{texto(p.ementa)}</p>
      <span className={styles.data}>Apresentada em {formatarData(dataDaFonte(p.data_apresentacao, p.data_apresentacao_original))}</span>
    </Card>
  )
}
