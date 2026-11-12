import { Link } from 'react-router-dom'
import { Badge, EmptyState, ErrorState, LoadingState, Table } from '@/components/ui'
import { itensDe } from '@/lib/api/types'
import { formatarData, texto } from '@/lib/format'
import { useVotosDoParlamentar } from '../hooks'

export function ParlamentarVotosTab({ id }: { id: number }) {
  const { data, loading, error } = useVotosDoParlamentar(id)
  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  const linhas = itensDe(data)
  if (!linhas.length) return <EmptyState texto="Nenhum voto coletado para este parlamentar." />
  return (
    <Table linhas={linhas} chave={(v) => v.votacao.id} colunas={[
      { titulo: 'Data', render: (v) => formatarData(v.votacao.data) },
      { titulo: 'Votação', render: (v) => <Link to={`/votacoes/${v.votacao.id}`}>{texto(v.votacao.descricao)}</Link>, largo: true },
      { titulo: 'Voto', render: (v) => <Badge tone="info">{texto(v.tipo_voto)}</Badge> },
    ]} />
  )
}
