import { EmptyState, ErrorState, LoadingState, SectionHeader } from '@/components/ui'
import { itensDe } from '@/lib/api/types'
import { ProposicaoCard } from '@/features/proposicoes/components'
import { useProposicoes } from '@/features/proposicoes/hooks'
import styles from './RecentProposicoes.module.css'

export function RecentProposicoes() {
  const { data, loading, error } = useProposicoes({ itens: 3, ordering: '-data_apresentacao' })
  const lista = itensDe(data)
  return (
    <section>
      <SectionHeader titulo="Proposições recentes" linkPara="/proposicoes" />
      {loading && <LoadingState />}
      {error && <ErrorState erro={error} />}
      {data && (lista.length === 0 ? <EmptyState /> : (
        <div className={styles.lista}>{lista.map((p) => <ProposicaoCard key={p.id} proposicao={p} />)}</div>
      ))}
    </section>
  )
}
