import { Link, useParams } from 'react-router-dom'
import { Card, EmptyState, ErrorState, FilterBar, LoadingState, PageHeader, Pagination, Table } from '@/components/ui'
import { useFiltros } from '@/hooks/useFiltros'
import { itensDe, totalDe } from '@/lib/api/types'
import { formatarData, texto } from '@/lib/format'
import { Badge } from '@/components/ui'
import { ListaProposicoes, PlacarVotos, VotacaoStatusBadge } from '../components'
import { useVotacao, useVotosDaVotacao } from '../hooks'
import styles from './VotacaoDetalhePage.module.css'

const POR_PAGINA = 50

export function VotacaoDetalhePage() {
  const { id } = useParams()
  const { data: v, loading, error } = useVotacao(id)
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['tipo_voto', 'sigla_partido', 'sigla_uf', 'ordering'])
  const votos = useVotosDaVotacao(id, { ...valores, pagina, itens: POR_PAGINA })

  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  if (!v) return null
  const lista = itensDe(votos.data)

  return (
    <>
      <PageHeader titulo={`Votação ${v.id}`} descricao={`${formatarData(v.data)} · ${texto(v.sigla_orgao)}`} acoes={<VotacaoStatusBadge aprovacao={v.aprovacao} />} />
      <div className={styles.pilha}>
        <Card><p>{texto(v.descricao)}</p></Card>
        <PlacarVotos placar={v.placar} />
        <ListaProposicoes titulo="Objetos possíveis (candidatos, não confirmados)" proposicoes={v.objetos_possiveis} />
        <ListaProposicoes titulo="Proposições afetadas" proposicoes={v.proposicoes_afetadas} />
      </div>

      <h2 className={styles.subtitulo}>Votos</h2>
      <FilterBar valores={valores} onAplicar={aplicar} campos={[
        { nome: 'tipo_voto', rotulo: 'Voto' },
        { nome: 'sigla_partido', rotulo: 'Partido' },
        { nome: 'sigla_uf', rotulo: 'UF' },
      ]} />
      {votos.loading && <LoadingState />}
      {votos.error && <ErrorState erro={votos.error} />}
      {votos.data && (lista.length === 0 ? <EmptyState /> : (
        <>
          <Table
            linhas={lista}
            chave={(x) => `${x.nome_parlamentar}-${x.parlamentar?.id}-${x.tipo_voto}`}
            ordering={valores.ordering}
            onOrdering={(o) => aplicar({ ...valores, ordering: o })}
            colunas={[
              { titulo: 'Parlamentar', render: (x) => x.parlamentar ? <Link to={`/parlamentares/${x.parlamentar.id}`}>{texto(x.nome_parlamentar)}</Link> : texto(x.nome_parlamentar), ordenarPor: 'nome_parlamentar' },
              { titulo: 'Partido', render: (x) => texto(x.sigla_partido), ordenarPor: 'sigla_partido' },
              { titulo: 'UF', render: (x) => texto(x.sigla_uf), ordenarPor: 'sigla_uf' },
              { titulo: 'Voto', render: (x) => <Badge tone="info">{texto(x.tipo_voto)}</Badge>, ordenarPor: 'tipo_voto' },
            ]}
          />
          <Pagination pagina={pagina} total={totalDe(votos.data)} porPagina={POR_PAGINA} onChange={irParaPagina} />
        </>
      ))}
    </>
  )
}
