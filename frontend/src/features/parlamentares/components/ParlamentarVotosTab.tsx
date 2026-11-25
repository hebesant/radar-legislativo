import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Badge, EmptyState, ErrorState, FilterBar, LoadingState, Pagination, Table } from '@/components/ui'
import { itensDe, totalDe } from '@/lib/api/types'
import { formatarData, texto } from '@/lib/format'
import { useVotosDoParlamentar } from '../hooks'

const POR_PAGINA = 50

const TIPOS_VOTO = ['Sim', 'Não', 'Abstenção', 'Obstrução', 'Art. 17'].map((v) => ({ valor: v, rotulo: v }))

export function ParlamentarVotosTab({ id }: { id: number }) {
  const [valores, setValores] = useState<Record<string, string>>({})
  const [pagina, setPagina] = useState(1)

  const { data, loading, error } = useVotosDoParlamentar(id, { ...valores, pagina, itens: POR_PAGINA })
  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  const linhas = itensDe(data)

  function aplicar(novos: Record<string, string>) {
    setValores(novos)
    setPagina(1)
  }

  return (
    <>
      <FilterBar
        valores={valores}
        onAplicar={aplicar}
        campos={[
          { nome: 'tipo_voto', rotulo: 'Voto', tipo: 'select', opcoes: TIPOS_VOTO },
          { nome: 'sigla_partido', rotulo: 'Partido (sigla)' },
          { nome: 'sigla_uf', rotulo: 'UF' },
        ]}
      />
      {!linhas.length
        ? <EmptyState texto="Nenhum voto encontrado com estes filtros." />
        : (
          <>
            <Table linhas={linhas} chave={(v) => v.votacao.id} colunas={[
              { titulo: 'Data', render: (v) => formatarData(v.votacao.data), ordenarPor: 'votacao__data' },
              { titulo: 'Votação', render: (v) => <Link to={`/votacoes/${v.votacao.id}`}>{texto(v.votacao.descricao)}</Link>, largo: true },
              { titulo: 'Partido', render: (v) => texto(v.sigla_partido) },
              { titulo: 'UF', render: (v) => texto(v.sigla_uf) },
              { titulo: 'Voto', render: (v) => <Badge tone="info">{texto(v.tipo_voto)}</Badge> },
            ]} />
            <Pagination pagina={pagina} total={totalDe(data)} porPagina={POR_PAGINA} onChange={setPagina} />
          </>
        )
      }
    </>
  )
}
