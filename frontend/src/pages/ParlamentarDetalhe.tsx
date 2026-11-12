import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Carregando, Erro, Vazio } from '../components/Estado'
import { PageHeader } from '../components/PageHeader'
import { Tabela } from '../components/Tabela'
import { useApi, itens } from '../hooks/useApi'
import type { Pagina } from '../services/api'
import type { ParlamentarDetalhe, ParlamentarHistorico, ProposicaoResumo, VotoDoParlamentar } from '../types/api'
import { data, dataHora, rotuloProposicao, texto } from '../utils/format'

type Aba = 'historico' | 'votos' | 'proposicoes'

export default function ParlamentarDetalhePage() {
  const { id } = useParams()
  const [aba, setAba] = useState<Aba>('historico')
  const { data: p, loading, error } = useApi<ParlamentarDetalhe>(`/parlamentares/${id}/`)
  if (loading) return <Carregando />
  if (error) return <Erro erro={error} />
  if (!p) return null

  return (
    <>
      <PageHeader titulo={texto(p.nome)} subtitulo={p.nome_civil ?? undefined} />
      <section className="card pessoa-topo">
        {p.url_foto && <img src={p.url_foto} alt="" />}
        <dl className="detalhes">
          <dt>E-mail</dt><dd>{texto(p.email)}</dd>
          <dt>Legislaturas</dt><dd>{p.legislaturas.join(', ') || '—'}</dd>
        </dl>
      </section>
      <div className="abas" role="tablist">
        {(['historico', 'votos', 'proposicoes'] as Aba[]).map((a) => (
          <button key={a} role="tab" aria-selected={aba === a} className={aba === a ? 'ativa' : ''} onClick={() => setAba(a)}>
            {a === 'historico' ? 'Histórico' : a === 'votos' ? 'Votos' : 'Proposições'}
          </button>
        ))}
      </div>
      {aba === 'historico' && <Historico id={p.id} />}
      {aba === 'votos' && <Votos id={p.id} />}
      {aba === 'proposicoes' && <Proposicoes id={p.id} />}
    </>
  )
}

function Historico({ id }: { id: number }) {
  const { data: resp, loading, error } = useApi<Pagina<ParlamentarHistorico>>(`/parlamentares/${id}/historico/`, { itens: 100 })
  if (loading) return <Carregando />
  if (error) return <Erro erro={error} />
  const linhas = itens(resp)
  if (!linhas.length) return <Vazio />
  return (
    <Tabela linhas={linhas} chave={(h) => h.id} colunas={[
      { titulo: 'Legislatura', render: (h) => h.legislatura },
      { titulo: 'Data', render: (h) => dataHora(h.data_hora) },
      { titulo: 'Partido', render: (h) => texto(h.sigla_partido) },
      { titulo: 'UF', render: (h) => texto(h.sigla_uf) },
      { titulo: 'Situação', render: (h) => texto(h.situacao) },
    ]} />
  )
}

function Votos({ id }: { id: number }) {
  const { data: resp, loading, error } = useApi<Pagina<VotoDoParlamentar>>(`/parlamentares/${id}/votos/`, { itens: 50 })
  if (loading) return <Carregando />
  if (error) return <Erro erro={error} />
  const linhas = itens(resp)
  if (!linhas.length) return <Vazio texto="Nenhum voto coletado para este parlamentar." />
  return (
    <Tabela linhas={linhas} chave={(v) => v.votacao.id} colunas={[
      { titulo: 'Data', render: (v) => data(v.votacao.data) },
      { titulo: 'Votação', render: (v) => <Link to={`/votacoes/${v.votacao.id}`}>{texto(v.votacao.descricao)}</Link>, className: 'largo' },
      { titulo: 'Voto', render: (v) => <span className="badge neutro">{texto(v.tipo_voto)}</span> },
    ]} />
  )
}

function Proposicoes({ id }: { id: number }) {
  const { data: resp, loading, error } = useApi<Pagina<ProposicaoResumo>>(`/parlamentares/${id}/proposicoes/`, { itens: 50 })
  if (loading) return <Carregando />
  if (error) return <Erro erro={error} />
  const linhas = itens(resp)
  if (!linhas.length) return <Vazio />
  return (
    <Tabela linhas={linhas} chave={(r) => r.id} colunas={[
      { titulo: 'Proposição', render: (r) => <Link to={`/proposicoes/${r.id}`}>{rotuloProposicao(r)}</Link> },
      { titulo: 'Ementa', render: (r) => <span className="truncar">{texto(r.ementa)}</span>, className: 'largo' },
    ]} />
  )
}
