import { Link } from 'react-router-dom'
import { EmptyState, ErrorState, LoadingState, Table } from '@/components/ui'
import { itensDe } from '@/lib/api/types'
import { formatarData, texto } from '@/lib/format'
import { VotacaoStatusBadge } from '@/features/votacoes/components'
import { useVotacoesDaProposicao } from '../hooks'

export function VotacoesDaProposicaoTab({ id }: { id: number }) {
  const { data, loading, error } = useVotacoesDaProposicao(id)
  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  const linhas = itensDe(data)
  if (!linhas.length) return <EmptyState />
  return (
    <Table linhas={linhas} chave={(v) => v.id} colunas={[
      { titulo: 'Data', render: (v) => formatarData(v.data) },
      { titulo: 'Órgão', render: (v) => texto(v.sigla_orgao) },
      { titulo: 'Descrição', render: (v) => <Link to={`/votacoes/${v.id}`}>{texto(v.descricao)}</Link>, largo: true },
      { titulo: 'Vínculo', render: (v) => [v.objeto_possivel && 'Objeto possível', v.afetada && 'Afetada'].filter(Boolean).join(' · ') || '—' },
      { titulo: 'Resultado', render: (v) => <VotacaoStatusBadge aprovacao={v.aprovacao} /> },
    ]} />
  )
}
