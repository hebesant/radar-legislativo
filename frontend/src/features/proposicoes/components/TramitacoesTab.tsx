import { EmptyState, ErrorState, LoadingState, Table } from '@/components/ui'
import { itensDe } from '@/lib/api/types'
import { dataDaFonte, formatarDataHora, texto } from '@/lib/format'
import { useTramitacoes } from '../hooks'

export function TramitacoesTab({ id }: { id: number }) {
  const { data, loading, error } = useTramitacoes(id)
  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  const linhas = itensDe(data)
  if (!linhas.length) return <EmptyState />
  return (
    <Table linhas={linhas} chave={(t) => t.sequencia} colunas={[
      { titulo: 'Data', render: (t) => formatarDataHora(dataDaFonte(t.data_hora, t.data_hora_original)) },
      { titulo: 'Órgão', render: (t) => texto(t.sigla_orgao) },
      { titulo: 'Tramitação', render: (t) => texto(t.descricao_tramitacao) },
      { titulo: 'Despacho', render: (t) => texto(t.despacho), largo: true },
    ]} />
  )
}
