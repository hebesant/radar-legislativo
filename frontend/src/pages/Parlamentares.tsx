import { Link } from 'react-router-dom'
import { Filtros } from '../components/Filtros'
import { useFiltros } from '../hooks/useFiltros'
import { PageHeader } from '../components/PageHeader'
import { Paginacao } from '../components/Paginacao'
import { Carregando, Erro, Vazio } from '../components/Estado'
import { useApi, itens, total } from '../hooks/useApi'
import type { Pagina } from '../services/api'
import type { Legislatura, Parlamentar } from '../types/api'

const POR_PAGINA = 24

export default function Parlamentares() {
  const { valores, pagina, aplicar, irParaPagina } = useFiltros(['nome', 'legislatura', 'sigla_partido', 'sigla_uf'])
  const legs = useApi<Pagina<Legislatura>>('/legislaturas/', { itens: 100 })
  const { data: resp, loading, error } = useApi<Pagina<Parlamentar>>('/parlamentares/', { ...valores, pagina, itens: POR_PAGINA })

  return (
    <>
      <PageHeader titulo="Parlamentares" subtitulo="Deputados com registro na base coletada." />
      <Filtros
        valores={valores}
        onAplicar={aplicar}
        campos={[
          { nome: 'nome', rotulo: 'Nome' },
          { nome: 'legislatura', rotulo: 'Legislatura', tipo: 'select', opcoes: itens(legs.data).map((l) => ({ valor: String(l.id), rotulo: String(l.id) })) },
          { nome: 'sigla_partido', rotulo: 'Partido (sigla)' },
          { nome: 'sigla_uf', rotulo: 'UF' },
        ]}
      />
      {loading && <Carregando />}
      {error && <Erro erro={error} />}
      {resp && (itens(resp).length === 0 ? <Vazio /> : (
        <>
          <section className="grid cards">
            {itens(resp).map((p) => (
              <Link key={p.id} to={`/parlamentares/${p.id}`} className="card pessoa">
                {p.url_foto ? <img src={p.url_foto} alt="" loading="lazy" /> : <div className="avatar" />}
                <strong>{p.nome}</strong>
              </Link>
            ))}
          </section>
          <Paginacao pagina={pagina} total={total(resp)} porPagina={POR_PAGINA} onChange={irParaPagina} />
        </>
      ))}
    </>
  )
}
