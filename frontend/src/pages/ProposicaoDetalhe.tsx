import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Aprovacao } from '../components/Aprovacao'
import { Carregando, Erro, Vazio } from '../components/Estado'
import { PageHeader } from '../components/PageHeader'
import { Tabela } from '../components/Tabela'
import { useApi, itens } from '../hooks/useApi'
import type { Pagina } from '../services/api'
import type { ProposicaoDetalhe, ProposicaoResumo, Tramitacao, VotacaoDaProposicao } from '../types/api'
import { data, dataHora, rotuloProposicao, texto } from '../utils/format'

type Aba = 'resumo' | 'tramitacoes' | 'votacoes' | 'relacionadas'
const ABAS: { id: Aba; rotulo: string }[] = [
  { id: 'resumo', rotulo: 'Resumo' },
  { id: 'tramitacoes', rotulo: 'Tramitações' },
  { id: 'votacoes', rotulo: 'Votações' },
  { id: 'relacionadas', rotulo: 'Relacionadas' },
]

export default function ProposicaoDetalhe() {
  const { id } = useParams()
  const [aba, setAba] = useState<Aba>('resumo')
  const { data: p, loading, error } = useApi<ProposicaoDetalhe>(`/proposicoes/${id}/`)

  if (loading) return <Carregando />
  if (error) return <Erro erro={error} />
  if (!p) return null

  return (
    <>
      <PageHeader titulo={rotuloProposicao(p)} subtitulo={p.descricao_tipo ?? undefined} />
      <div className="abas" role="tablist">
        {ABAS.map((a) => (
          <button key={a.id} role="tab" aria-selected={aba === a.id} className={aba === a.id ? 'ativa' : ''} onClick={() => setAba(a.id)}>
            {a.rotulo}
          </button>
        ))}
      </div>
      {aba === 'resumo' && (
        <section className="card">
          <p>{texto(p.ementa)}</p>
          {p.ementa_detalhada && <p className="muted">{p.ementa_detalhada}</p>}
          <dl className="detalhes">
            <dt>Situação</dt><dd>{texto(p.descricao_situacao)}</dd>
            <dt>Apresentação</dt><dd>{data(p.data_apresentacao)}</dd>
            <dt>Palavras-chave</dt><dd>{texto(p.keywords)}</dd>
            <dt>Temas</dt><dd>{p.temas.length ? p.temas.map((t) => <span key={t.cod} className="badge neutro">{t.nome}</span>) : '—'}</dd>
            <dt>Autores</dt>
            <dd>
              {p.autores.length ? p.autores.map((a, i) => (
                <div key={i}>{a.parlamentar ? <Link to={`/parlamentares/${a.parlamentar.id}`}>{a.nome}</Link> : a.nome}</div>
              )) : '—'}
            </dd>
            {p.url_inteiro_teor && (<><dt>Inteiro teor</dt><dd><a href={p.url_inteiro_teor} target="_blank" rel="noreferrer">Abrir documento</a></dd></>)}
          </dl>
        </section>
      )}
      {aba === 'tramitacoes' && <Tramitacoes id={p.id} />}
      {aba === 'votacoes' && <VotacoesDaProposicao id={p.id} />}
      {aba === 'relacionadas' && <Relacionadas id={p.id} />}
    </>
  )
}

function Tramitacoes({ id }: { id: number }) {
  const { data: resp, loading, error } = useApi<Pagina<Tramitacao>>(`/proposicoes/${id}/tramitacoes/`, { itens: 100 })
  if (loading) return <Carregando />
  if (error) return <Erro erro={error} />
  const linhas = itens(resp)
  if (!linhas.length) return <Vazio />
  return (
    <Tabela linhas={linhas} chave={(t) => t.sequencia} colunas={[
      { titulo: 'Data', render: (t) => dataHora(t.data_hora) },
      { titulo: 'Órgão', render: (t) => texto(t.sigla_orgao) },
      { titulo: 'Tramitação', render: (t) => texto(t.descricao_tramitacao) },
      { titulo: 'Despacho', render: (t) => <span className="truncar">{texto(t.despacho)}</span>, className: 'largo' },
    ]} />
  )
}

function VotacoesDaProposicao({ id }: { id: number }) {
  const { data: resp, loading, error } = useApi<Pagina<VotacaoDaProposicao>>(`/proposicoes/${id}/votacoes/`)
  if (loading) return <Carregando />
  if (error) return <Erro erro={error} />
  const linhas = itens(resp)
  if (!linhas.length) return <Vazio />
  return (
    <Tabela linhas={linhas} chave={(v) => v.id} colunas={[
      { titulo: 'Data', render: (v) => data(v.data) },
      { titulo: 'Órgão', render: (v) => texto(v.sigla_orgao) },
      { titulo: 'Descrição', render: (v) => <Link to={`/votacoes/${v.id}`}>{texto(v.descricao)}</Link>, className: 'largo' },
      { titulo: 'Vínculo', render: (v) => [v.objeto_possivel && 'Objeto possível', v.afetada && 'Afetada'].filter(Boolean).join(' · ') || '—' },
      { titulo: 'Resultado', render: (v) => <Aprovacao valor={v.aprovacao} /> },
    ]} />
  )
}

function Relacionadas({ id }: { id: number }) {
  const { data: resp, loading, error } = useApi<Pagina<ProposicaoResumo>>(`/proposicoes/${id}/relacionadas/`)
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
