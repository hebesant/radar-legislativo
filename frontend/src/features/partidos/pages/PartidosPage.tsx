import { EmptyState, ErrorState, FilterBar, LoadingState, PageHeader, Pagination } from '@/components/ui'
import { useFiltros } from '@/hooks/useFiltros'
import { itensDe, totalDe } from '@/lib/api/types'
import { PartidoCard } from '../components'
import { usePartidos } from '../hooks'
import styles from './PartidosPage.module.css'

const POR_PAGINA = 24

export function PartidosPage() {
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['ordering'])
  const { data, loading, error } = usePartidos({ ...valores, pagina, itens: POR_PAGINA })
  const lista = itensDe(data)

  return (
    <>
      <PageHeader titulo="Partidos" descricao="Partidos políticos com registro na base coletada." />
      <FilterBar
        valores={valores}
        onAplicar={aplicar}
        campos={[
          {
            nome: 'ordering',
            rotulo: 'Ordenar por',
            tipo: 'select',
            opcoes: [
              { valor: 'sigla', rotulo: 'Sigla (A→Z)' },
              { valor: '-sigla', rotulo: 'Sigla (Z→A)' },
              { valor: 'nome', rotulo: 'Nome (A→Z)' },
              { valor: '-nome', rotulo: 'Nome (Z→A)' },
            ],
          },
        ]}
      />
      {loading && <LoadingState />}
      {error && <ErrorState erro={error} />}
      {data && (lista.length === 0 ? <EmptyState /> : (
        <>
          <div className={styles.grid}>{lista.map((p) => <PartidoCard key={p.id} partido={p} />)}</div>
          <Pagination pagina={pagina} total={totalDe(data)} porPagina={POR_PAGINA} onChange={irParaPagina} />
        </>
      ))}
    </>
  )
}
