import { Link, useParams } from 'react-router-dom'
import { Aprovacao } from '../components/Aprovacao'
import { Carregando, Erro, Vazio } from '../components/Estado'
import { Filtros } from '../components/Filtros'
import { useFiltros } from '../hooks/useFiltros'
import { PageHeader } from '../components/PageHeader'
import { Paginacao } from '../components/Paginacao'
import { Tabela } from '../components/Tabela'
import { useApi, itens, total } from '../hooks/useApi'
import type { Pagina } from '../services/api'
import type { ProposicaoResumo, VotacaoDetalhe, Voto } from '../types/api'
import { data, rotuloProposicao, texto } from '../utils/format'

const POR_PAGINA = 50

function ListaProposicoes({ titulo, linhas }: { titulo: string; linhas: ProposicaoResumo[] }) {
  if (!linhas.length) return null
  return (
    <section className="card">
      <h2>{titulo}</h2>
      <ul>
        {linhas.map((p) => (
          <li key={p.id}><Link to={`/proposicoes/${p.id}`}>{rotuloProposicao(p)}</Link> — <span className="muted">{texto(p.ementa)}</span></li>
        ))}
      </ul>
    </section>
  )
}

export default function VotacaoDetalhePage() {
  const { id } = useParams()
  const { data: v, loading, error } = useApi<VotacaoDetalhe>(`/votacoes/${id}/`)
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['tipo_voto', 'sigla_partido', 'sigla_uf'])
  const votos = useApi<Pagina<Voto>>(`/votacoes/${id}/votos/`, { ...valores, pagina, itens: POR_PAGINA })

  if (loading) return <Carregando />
  if (error) return <Erro erro={error} />
  if (!v) return null
  const maior = Math.max(1, ...v.placar.map((p) => p.total))

  return (
    <>
      <PageHeader titulo={`Votação ${v.id}`} subtitulo={`${data(v.data)} · ${texto(v.sigla_orgao)}`} acoes={<Aprovacao valor={v.aprovacao} />} />
      <section className="card"><p>{texto(v.descricao)}</p></section>
      <section className="card">
        <h2>Placar</h2>
        {v.placar.length === 0 ? <p className="muted">Sem votos coletados.</p> : v.placar.map((p) => (
          <div key={p.tipo_voto} className="barra-linha">
            <span>{p.tipo_voto}</span>
            <div className="barra"><div style={{ width: `${(p.total / maior) * 100}%` }} /></div>
            <strong>{p.total}</strong>
          </div>
        ))}
      </section>
      <ListaProposicoes titulo="Objetos possíveis (candidatos, não confirmados)" linhas={v.objetos_possiveis} />
      <ListaProposicoes titulo="Proposições afetadas" linhas={v.proposicoes_afetadas} />
      <h2>Votos</h2>
      <Filtros valores={valores} onAplicar={aplicar} campos={[
        { nome: 'tipo_voto', rotulo: 'Voto' },
        { nome: 'sigla_partido', rotulo: 'Partido' },
        { nome: 'sigla_uf', rotulo: 'UF' },
      ]} />
      {votos.loading && <Carregando />}
      {votos.error && <Erro erro={votos.error} />}
      {votos.data && (itens(votos.data).length === 0 ? <Vazio /> : (
        <>
          <Tabela linhas={itens(votos.data)} chave={(x) => `${x.nome_parlamentar}-${x.parlamentar?.id}-${x.tipo_voto}`} colunas={[
            { titulo: 'Parlamentar', render: (x) => x.parlamentar ? <Link to={`/parlamentares/${x.parlamentar.id}`}>{texto(x.nome_parlamentar)}</Link> : texto(x.nome_parlamentar) },
            { titulo: 'Partido', render: (x) => texto(x.sigla_partido) },
            { titulo: 'UF', render: (x) => texto(x.sigla_uf) },
            { titulo: 'Voto', render: (x) => <span className="badge neutro">{texto(x.tipo_voto)}</span> },
          ]} />
          <Paginacao pagina={pagina} total={total(votos.data)} porPagina={POR_PAGINA} onChange={irParaPagina} />
        </>
      ))}
    </>
  )
}
