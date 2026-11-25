import { EmptyState, ErrorState, FilterBar, LoadingState, PageHeader, Pagination } from '@/components/ui'
import { useFiltros } from '@/hooks/useFiltros'
import { itensDe, totalDe } from '@/lib/api/types'
import { ProposicaoCard } from '../components'
import { useProposicoes, useTemas } from '../hooks'
import styles from './ProposicoesPage.module.css'

const POR_PAGINA = 18
const TIPOS = ['PL', 'PLP', 'PEC', 'MPV'].map((v) => ({ valor: v, rotulo: v }))

export function ProposicoesPage() {
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['q', 'sigla_tipo', 'ano', 'numero', 'tema'])
  const temas = useTemas()
  const { data, loading, error } = useProposicoes({ ...valores, pagina, itens: POR_PAGINA })
  const lista = itensDe(data)

  const opcoesTemas = itensDe(temas.data).map((t) => ({
    valor: String(t.cod),
    rotulo: t.nome ?? String(t.cod),
  }))

  return (
    <>
      <PageHeader titulo="Proposições" descricao="PL, PLP, PEC e MPV coletados da Câmara dos Deputados." />
      <FilterBar
        valores={valores}
        onAplicar={aplicar}
        campos={[
          { nome: 'q', rotulo: 'Busca (ementa)' },
          { nome: 'sigla_tipo', rotulo: 'Tipo', tipo: 'select', opcoes: TIPOS },
          { nome: 'ano', rotulo: 'Ano', tipo: 'number' },
          { nome: 'numero', rotulo: 'Número', tipo: 'number' },
          { nome: 'tema', rotulo: 'Tema', tipo: 'select', opcoes: opcoesTemas },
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
