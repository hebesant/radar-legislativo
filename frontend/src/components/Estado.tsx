import { ApiError } from '../services/api'

export function Carregando({ texto = 'Carregando…' }: { texto?: string }) {
  return <p className="estado">{texto}</p>
}

export function Erro({ erro }: { erro: Error }) {
  const detalhe = erro instanceof ApiError ? `${erro.status} · ${erro.codigo}` : ''
  return (
    <div className="estado erro" role="alert">
      <strong>Não foi possível carregar os dados.</strong>
      <span>{erro.message}</span>
      {detalhe && <small>{detalhe}</small>}
    </div>
  )
}

export function Vazio({ texto = 'Nenhum resultado encontrado.' }: { texto?: string }) {
  return <p className="estado">{texto}</p>
}
