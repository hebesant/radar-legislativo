import { Link } from 'react-router-dom'
import { Aprovacao } from '../components/Aprovacao'
import { Filtros } from '../components/Filtros'
import { useFiltros } from '../hooks/useFiltros'
import { PageHeader } from '../components/PageHeader'
import { Paginacao } from '../components/Paginacao'
import { Carregando, Erro, Vazio } from '../components/Estado'
import { Tabela } from '../components/Tabela'
import { useApi, itens, total } from '../hooks/useApi'
import type { Pagina } from '../services/api'
import type { VotacaoResumo } from '../types/api'
import { data, texto } from '../utils/format'

const POR_PAGINA = 20

export default function Votacoes() {
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['data_inicio', 'data_fim', 'sigla_orgao', 'aprovacao'])
  const { data: resp, loading, error } = useApi<Pagina<VotacaoResumo>>('/votacoes/', { ...valores, pagina, itens: POR_PAGINA })

  return (
    <>
      <PageHeader titulo="Votações" subtitulo="Plenário e comissões." />
      <Filtros
        valores={valores}
        onAplicar={aplicar}
        campos={[
          { nome: 'data_inicio', rotulo: 'De', tipo: 'date' },
          { nome: 'data_fim', rotulo: 'Até', tipo: 'date' },
          { nome: 'sigla_orgao', rotulo: 'Órgão (sigla)' },
          { nome: 'aprovacao', rotulo: 'Resultado', tipo: 'select', opcoes: [{ valor: 'true', rotulo: 'Aprovada' }, { valor: 'false', rotulo: 'Rejeitada' }] },
        ]}
      />
      {loading && <Carregando />}
      {error && <Erro erro={error} />}
      {resp && (itens(resp).length === 0 ? <Vazio /> : (
        <>
          <Tabela linhas={itens(resp)} chave={(v) => v.id} colunas={[
            { titulo: 'Data', render: (v) => data(v.data) },
            { titulo: 'Órgão', render: (v) => texto(v.sigla_orgao) },
            { titulo: 'Descrição', render: (v) => <Link to={`/votacoes/${v.id}`}><span className="truncar">{texto(v.descricao)}</span></Link>, className: 'largo' },
            { titulo: 'Resultado', render: (v) => <Aprovacao valor={v.aprovacao} /> },
          ]} />
          <Paginacao pagina={pagina} total={total(resp)} porPagina={POR_PAGINA} onChange={irParaPagina} />
        </>
      ))}
    </>
  )
}
