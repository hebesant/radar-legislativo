import { Link } from 'react-router-dom'
import { EmptyState, ErrorState, LoadingState, Table } from '@/components/ui'
import { itensDe } from '@/lib/api/types'
import { texto } from '@/lib/format'
import { rotuloProposicao } from '@/features/proposicoes/components'
import { useProposicoesDoParlamentar } from '../hooks'

export function ParlamentarProposicoesTab({ id }: { id: number }) {
  const { data, loading, error } = useProposicoesDoParlamentar(id)
  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  const linhas = itensDe(data)
  if (!linhas.length) return <EmptyState />
  return (
    <Table linhas={linhas} chave={(p) => p.id} colunas={[
      { titulo: 'Proposição', render: (p) => <Link to={`/proposicoes/${p.id}`}>{rotuloProposicao(p)}</Link> },
      { titulo: 'Ementa', render: (p) => texto(p.ementa), largo: true },
    ]} />
  )
}
