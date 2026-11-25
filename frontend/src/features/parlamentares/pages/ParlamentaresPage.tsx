import { EmptyState, ErrorState, FilterBar, LoadingState, PageHeader, Pagination } from '@/components/ui'
import { usePartidos } from '@/features/partidos/hooks'
import { useFiltros } from '@/hooks/useFiltros'
import { itensDe, totalDe } from '@/lib/api/types'
import { ParlamentarCard } from '../components'
import { useLegislaturas, useParlamentares } from '../hooks'
import styles from './ParlamentaresPage.module.css'

const POR_PAGINA = 24

export function ParlamentaresPage() {
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['nome', 'legislatura', 'sigla_partido', 'sigla_uf', 'ordering'])
  const legislaturas = useLegislaturas()
  const partidos = usePartidos({ itens: 100, ordering: 'sigla' })
  const { data, loading, error } = useParlamentares({ ...valores, pagina, itens: POR_PAGINA })
  const lista = itensDe(data)

  return (
    <>
      <PageHeader titulo="Parlamentares" descricao="Deputados com registro na base coletada." />
      <FilterBar
        valores={valores}
        onAplicar={aplicar}
        campos={[
          { nome: 'nome', rotulo: 'Nome' },
          { nome: 'legislatura', rotulo: 'Legislatura', tipo: 'select', opcoes: itensDe(legislaturas.data).map((l) => ({ valor: String(l.id), rotulo: String(l.id) })) },
          { nome: 'sigla_partido', rotulo: 'Partido', tipo: 'select', opcoes: itensDe(partidos.data).map((p) => ({ valor: p.sigla, rotulo: `${p.sigla} — ${p.nome}` })) },
          { nome: 'sigla_uf', rotulo: 'UF' },
          { nome: 'ordering', rotulo: 'Ordenar por', tipo: 'select', opcoes: [{ valor: 'nome', rotulo: 'Nome (A→Z)' }, { valor: '-nome', rotulo: 'Nome (Z→A)' }] },
        ]}
      />
      {loading && <LoadingState />}
      {error && <ErrorState erro={error} />}
      {data && (lista.length === 0 ? <EmptyState /> : (
        <>
          <div className={styles.grid}>{lista.map((p) => <ParlamentarCard key={p.id} parlamentar={p} />)}</div>
          <Pagination pagina={pagina} total={totalDe(data)} porPagina={POR_PAGINA} onChange={irParaPagina} />
        </>
      ))}
    </>
  )
}
