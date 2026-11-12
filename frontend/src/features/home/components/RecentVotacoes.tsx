import { EmptyState, ErrorState, LoadingState, SectionHeader } from '@/components/ui'
import { itensDe } from '@/lib/api/types'
import { VotacaoCard } from '@/features/votacoes/components'
import { useVotacoes } from '@/features/votacoes/hooks'
import styles from './RecentVotacoes.module.css'

export function RecentVotacoes() {
  const { data, loading, error } = useVotacoes({ itens: 3, ordering: '-data' })
  const lista = itensDe(data)
  return (
    <section>
      <SectionHeader titulo="Últimas votações" linkPara="/votacoes" />
      {loading && <LoadingState />}
      {error && <ErrorState erro={error} />}
      {data && (lista.length === 0 ? <EmptyState /> : (
        <div className={styles.lista}>{lista.map((v) => <VotacaoCard key={v.id} votacao={v} />)}</div>
      ))}
    </section>
  )
}
