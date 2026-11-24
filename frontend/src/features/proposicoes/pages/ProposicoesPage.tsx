import { EmptyState, ErrorState, FilterBar, LoadingState, PageHeader, Pagination } from '@/components/ui'
import { useFiltros } from '@/hooks/useFiltros'
import { itensDe, totalDe } from '@/lib/api/types'
import { ProposicaoCard } from '../components'
import { useProposicoes, useTiposDeProposicao } from '../hooks'
import styles from './ProposicoesPage.module.css'

const POR_PAGINA = 18

export function ProposicoesPage() {
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['q', 'sigla_tipo', 'ano', 'numero'])
  const { data, loading, error } = useProposicoes({ ...valores, pagina, itens: POR_PAGINA })
  // Tipos vêm da própria base (a amostra inclui requerimentos, pareceres etc.).
  const tipos = (useTiposDeProposicao().data ?? []).map((t) => ({
    valor: t.sigla_tipo,
    rotulo: `${t.sigla_tipo} (${t.total})`,
  }))
  const lista = itensDe(data)

  return (
    <>
      <PageHeader titulo="Proposições" descricao="Proposições coletadas da Câmara dos Deputados." />
      <FilterBar
        valores={valores}
        onAplicar={aplicar}
        campos={[
          { nome: 'q', rotulo: 'Busca (ementa)' },
          { nome: 'sigla_tipo', rotulo: 'Tipo', tipo: 'select', opcoes: tipos },
          { nome: 'ano', rotulo: 'Ano', tipo: 'number' },
          { nome: 'numero', rotulo: 'Número', tipo: 'number' },
        ]}
      />
      {loading && <LoadingState />}
      {error && <ErrorState erro={error} />}
      {data && (lista.length === 0 ? <EmptyState /> : (
        <>
          <div className={styles.lista}>{lista.map((p) => <ProposicaoCard key={p.id} proposicao={p} />)}</div>
          <Pagination pagina={pagina} total={totalDe(data)} porPagina={POR_PAGINA} onChange={irParaPagina} />
        </>
      ))}
    </>
  )
}
