import { Link } from 'react-router-dom'
import { EmptyState, ErrorState, LoadingState, Table } from '@/components/ui'
import { itensDe } from '@/lib/api/types'
import { dataDaFonte, formatarDataHora, texto } from '@/lib/format'
import { useHistorico } from '../hooks'

export function ParlamentarHistoricoTab({ id }: { id: number }) {
  const { data, loading, error } = useHistorico(id)
  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  const linhas = itensDe(data)
  if (!linhas.length) return <EmptyState />
  return (
    <Table linhas={linhas} chave={(h) => h.id} colunas={[
      { titulo: 'Legislatura', render: (h) => h.legislatura },
      { titulo: 'Data', render: (h) => formatarDataHora(dataDaFonte(h.data_hora, h.data_hora_original)) },
      { titulo: 'Partido', render: (h) => h.partido ? <Link to={`/partidos/${h.partido}`}>{texto(h.sigla_partido)}</Link> : texto(h.sigla_partido) },
      { titulo: 'UF', render: (h) => texto(h.sigla_uf) },
      { titulo: 'Situação', render: (h) => texto(h.situacao) },
    ]} />
  )
}
