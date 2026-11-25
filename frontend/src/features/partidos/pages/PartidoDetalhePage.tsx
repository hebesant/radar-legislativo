import { useParams } from 'react-router-dom'
import { ButtonLink, Card, DetailList, EmptyState, ErrorState, FilterBar, LoadingState, PageHeader, Pagination, SectionHeader } from '@/components/ui'
import { ParlamentarCard } from '@/features/parlamentares/components'
import { useLegislaturas, useParlamentares } from '@/features/parlamentares/hooks'
import { useFiltros } from '@/hooks/useFiltros'
import { itensDe, totalDe } from '@/lib/api/types'
import { formatarNumero } from '@/lib/format'
import { usePartido } from '../hooks'
import styles from './PartidoDetalhePage.module.css'

const POR_PAGINA = 24

export function PartidoDetalhePage() {
  const { id } = useParams()
  const { data: partido, loading, error } = usePartido(id)
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['nome', 'legislatura', 'sigla_uf', 'ordering'])
  const legislaturas = useLegislaturas()
  const parlamentares = useParlamentares(
    partido
      ? { sigla_partido: partido.sigla, ...valores, pagina, itens: POR_PAGINA }
      : null,
  )

  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  if (!partido) return null

  const lista = itensDe(parlamentares.data)
  const totalParlamentares = parlamentares.data ? formatarNumero(totalDe(parlamentares.data)) : '…'

  return (
    <>
      <PageHeader
        titulo={partido.sigla}
        descricao={partido.nome}
        acoes={(
          <ButtonLink to={`/parlamentares?sigla_partido=${encodeURIComponent(partido.sigla)}`} variant="secondary">
            Abrir na lista de parlamentares
          </ButtonLink>
        )}
      />
      <Card className={styles.topo}>
        {partido.url_logo && <img className={styles.logo} src={partido.url_logo} alt={`Logo ${partido.sigla}`} />}
        <DetailList itens={[
          { rotulo: 'Sigla', valor: partido.sigla },
          { rotulo: 'Nome', valor: partido.nome },
          { rotulo: 'Parlamentares vinculados', valor: parlamentares.error ? '—' : totalParlamentares },
        ]} />
      </Card>

      <section className={styles.secao}>
        <SectionHeader titulo="Parlamentares vinculados" />
        <p className={styles.nota}>
          Deputados com registro de histórico partidário na sigla {partido.sigla} (restrito à legislatura, quando selecionada).
        </p>
        <FilterBar
          valores={valores}
          onAplicar={aplicar}
          campos={[
            { nome: 'nome', rotulo: 'Nome' },
            {
              nome: 'legislatura',
              rotulo: 'Legislatura',
              tipo: 'select',
              opcoes: itensDe(legislaturas.data).map((l) => ({ valor: String(l.id), rotulo: String(l.id) })),
            },
            { nome: 'sigla_uf', rotulo: 'UF' },
            {
              nome: 'ordering',
              rotulo: 'Ordenar por',
              tipo: 'select',
              opcoes: [
                { valor: 'nome', rotulo: 'Nome (A→Z)' },
                { valor: '-nome', rotulo: 'Nome (Z→A)' },
              ],
            },
          ]}
        />
        {parlamentares.loading && <LoadingState />}
        {parlamentares.error && <ErrorState erro={parlamentares.error} />}
        {parlamentares.data && (lista.length === 0 ? <EmptyState texto="Nenhum parlamentar encontrado para este partido." /> : (
          <>
            <div className={styles.grid}>
              {lista.map((p) => <ParlamentarCard key={p.id} parlamentar={p} />)}
            </div>
            <Pagination pagina={pagina} total={totalDe(parlamentares.data)} porPagina={POR_PAGINA} onChange={irParaPagina} />
          </>
        ))}
      </section>
    </>
  )
}
