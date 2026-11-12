import { Link } from 'react-router-dom'
import { Filtros } from '../components/Filtros'
import { useFiltros } from '../hooks/useFiltros'
import { PageHeader } from '../components/PageHeader'
import { Paginacao } from '../components/Paginacao'
import { Carregando, Erro, Vazio } from '../components/Estado'
import { Tabela } from '../components/Tabela'
import { useApi, itens, total } from '../hooks/useApi'
import type { Pagina } from '../services/api'
import type { ProposicaoResumo } from '../types/api'
import { data, rotuloProposicao } from '../utils/format'

const POR_PAGINA = 20

export default function Proposicoes() {
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['q', 'sigla_tipo', 'ano', 'numero'])
  const { data: resp, loading, error } = useApi<Pagina<ProposicaoResumo>>('/proposicoes/', {
    ...valores,
    pagina,
    itens: POR_PAGINA,
  })

  return (
    <>
      <PageHeader titulo="Proposições" subtitulo="PL, PLP, PEC e MPV coletados da Câmara." />
      <Filtros
        valores={valores}
        onAplicar={aplicar}
        campos={[
          { nome: 'q', rotulo: 'Busca (ementa)' },
          { nome: 'sigla_tipo', rotulo: 'Tipo', tipo: 'select', opcoes: ['PL', 'PLP', 'PEC', 'MPV'].map((v) => ({ valor: v, rotulo: v })) },
          { nome: 'ano', rotulo: 'Ano', tipo: 'number' },
          { nome: 'numero', rotulo: 'Número', tipo: 'number' },
        ]}
      />
      {loading && <Carregando />}
      {error && <Erro erro={error} />}
      {resp && (itens(resp).length === 0 ? <Vazio /> : (
        <>
          <Tabela
            linhas={itens(resp)}
            chave={(p) => p.id}
            colunas={[
              { titulo: 'Proposição', render: (p) => <Link to={`/proposicoes/${p.id}`}>{rotuloProposicao(p)}</Link> },
              { titulo: 'Ementa', render: (p) => <span className="truncar">{p.ementa}</span>, className: 'largo' },
              { titulo: 'Apresentação', render: (p) => data(p.data_apresentacao) },
              { titulo: 'Situação', render: (p) => p.descricao_situacao ?? '—' },
            ]}
          />
          <Paginacao pagina={pagina} total={total(resp)} porPagina={POR_PAGINA} onChange={irParaPagina} />
        </>
      ))}
    </>
  )
}
