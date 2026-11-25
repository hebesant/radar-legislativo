import { Link } from 'react-router-dom'
import { EmptyState, ErrorState, FilterBar, LoadingState, PageHeader, Pagination, Table } from '@/components/ui'
import { useFiltros } from '@/hooks/useFiltros'
import { itensDe, totalDe } from '@/lib/api/types'
import { formatarData, texto } from '@/lib/format'
import { VotacaoStatusBadge } from '../components'
import { useVotacoes } from '../hooks'

const POR_PAGINA = 20

export function VotacoesPage() {
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['data_inicio', 'data_fim', 'sigla_orgao', 'aprovacao', 'ordering'])
  const { data, loading, error } = useVotacoes({ ...valores, pagina, itens: POR_PAGINA })
  const lista = itensDe(data)

  return (
    <>
      <PageHeader titulo="Votações" descricao="Votações de Plenário e comissões." />
      <FilterBar
        valores={valores}
        onAplicar={aplicar}
        campos={[
          { nome: 'data_inicio', rotulo: 'De', tipo: 'date' },
          { nome: 'data_fim', rotulo: 'Até', tipo: 'date' },
          { nome: 'sigla_orgao', rotulo: 'Órgão (sigla)' },
          { nome: 'aprovacao', rotulo: 'Resultado', tipo: 'select', opcoes: [{ valor: 'true', rotulo: 'Aprovada' }, { valor: 'false', rotulo: 'Rejeitada' }] },
        ]}
      />
      {loading && <LoadingState />}
      {error && <ErrorState erro={error} />}
      {data && (lista.length === 0 ? <EmptyState /> : (
        <>
          <Table
            linhas={lista}
            chave={(v) => v.id}
            ordering={valores.ordering}
            onOrdering={(o) => aplicar({ ...valores, ordering: o })}
            colunas={[
              { titulo: 'Data', render: (v) => formatarData(v.data), ordenarPor: 'data' },
              { titulo: 'Órgão', render: (v) => texto(v.sigla_orgao), ordenarPor: 'sigla_orgao' },
              { titulo: 'Descrição', render: (v) => <Link to={`/votacoes/${v.id}`}>{texto(v.descricao)}</Link>, largo: true },
              { titulo: 'Resultado', render: (v) => <VotacaoStatusBadge aprovacao={v.aprovacao} /> },
            ]}
          />
          <Pagination pagina={pagina} total={totalDe(data)} porPagina={POR_PAGINA} onChange={irParaPagina} />
        </>
      ))}
    </>
  )
}
