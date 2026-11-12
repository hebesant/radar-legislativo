import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Aprovacao } from '../components/Aprovacao'
import { Carregando, Erro, Vazio } from '../components/Estado'
import { useApi, itens, total } from '../hooks/useApi'
import type { Pagina } from '../services/api'
import type { ProposicaoResumo, VotacaoResumo } from '../types/api'
import { data, rotuloProposicao, texto } from '../utils/format'

function Contador({ rotulo, path, to }: { rotulo: string; path: string; to: string }) {
  const { data: resp, loading, error } = useApi<Pagina<unknown>>(path, { itens: 1 })
  return (
    <Link to={to} className="stat">
      <strong>{loading ? '…' : error ? '—' : total(resp).toLocaleString('pt-BR')}</strong>
      <span>{rotulo}</span>
    </Link>
  )
}

function Hero() {
  const navigate = useNavigate()
  const [q, setQ] = useState('')
  const buscar = (e: FormEvent) => {
    e.preventDefault()
    navigate(q.trim() ? `/proposicoes?q=${encodeURIComponent(q.trim())}` : '/proposicoes')
  }
  return (
    <section className="hero">
      <h1>Acompanhe o que acontece no Congresso</h1>
      <p>Proposições, parlamentares e votações da Câmara dos Deputados em um só lugar, de forma clara e consultável.</p>
      <form className="hero-busca" role="search" onSubmit={buscar}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Busque por tema, ementa ou palavra-chave" aria-label="Buscar proposições" />
        <button type="submit">Buscar</button>
      </form>
    </section>
  )
}

function ProposicoesRecentes() {
  const { data: resp, loading, error } = useApi<Pagina<ProposicaoResumo>>('/proposicoes/', { itens: 6, ordering: '-data_apresentacao' })
  return (
    <section className="secao">
      <div className="secao-topo"><h2>Proposições recentes</h2><Link to="/proposicoes">Ver todas →</Link></div>
      {loading && <Carregando />}
      {error && <Erro erro={error} />}
      {resp && (itens(resp).length === 0 ? <Vazio /> : (
        <div className="grid noticias">
          {itens(resp).map((p) => (
            <Link key={p.id} to={`/proposicoes/${p.id}`} className="card noticia">
              <span className="badge neutro">{rotuloProposicao(p)}</span>
              <h3 className="truncar">{texto(p.ementa)}</h3>
              <small className="muted">{data(p.data_apresentacao)} · {texto(p.descricao_situacao)}</small>
            </Link>
          ))}
        </div>
      ))}
    </section>
  )
}

function UltimasVotacoes() {
  const { data: resp, loading, error } = useApi<Pagina<VotacaoResumo>>('/votacoes/', { itens: 5, ordering: '-data' })
  return (
    <section className="secao">
      <div className="secao-topo"><h2>Últimas votações</h2><Link to="/votacoes">Ver todas →</Link></div>
      {loading && <Carregando />}
      {error && <Erro erro={error} />}
      {resp && (itens(resp).length === 0 ? <Vazio /> : (
        <ul className="lista-simples card">
          {itens(resp).map((v) => (
            <li key={v.id}>
              <Link to={`/votacoes/${v.id}`}>
                <span className="muted">{data(v.data)} · {texto(v.sigla_orgao)}</span>
                <span className="truncar">{texto(v.descricao)}</span>
              </Link>
              <Aprovacao valor={v.aprovacao} />
            </li>
          ))}
        </ul>
      ))}
    </section>
  )
}

export default function Inicio() {
  return (
    <>
      <Hero />
      <section className="stats">
        <Contador rotulo="Proposições" path="/proposicoes/" to="/proposicoes" />
        <Contador rotulo="Parlamentares" path="/parlamentares/" to="/parlamentares" />
        <Contador rotulo="Votações" path="/votacoes/" to="/votacoes" />
        <Contador rotulo="Partidos" path="/partidos/" to="/parlamentares" />
      </section>
      <ProposicoesRecentes />
      <UltimasVotacoes />
      <section className="secao">
        <h2>Explore</h2>
        <div className="grid explore">
          <Link to="/proposicoes" className="card"><h3>Proposições</h3><p className="muted">PLs, PECs, PLPs e MPVs com tramitação, autores e votações.</p></Link>
          <Link to="/parlamentares" className="card"><h3>Parlamentares</h3><p className="muted">Histórico partidário, votos e autoria de cada deputado.</p></Link>
          <Link to="/votacoes" className="card"><h3>Votações</h3><p className="muted">Placar, resultado e votos individuais em plenário e comissões.</p></Link>
        </div>
      </section>
    </>
  )
}
