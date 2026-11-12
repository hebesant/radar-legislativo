import type { ReactNode } from 'react'

export interface CampoFiltro {
  nome: string
  rotulo: string
  tipo?: 'text' | 'number' | 'date' | 'select'
  opcoes?: { valor: string; rotulo: string }[]
}

interface Props {
  campos: CampoFiltro[]
  valores: Record<string, string>
  onAplicar: (valores: Record<string, string>) => void
  extra?: ReactNode
}

export function Filtros({ campos, valores, onAplicar, extra }: Props) {
  return (
    <form
      className="filtros"
      key={JSON.stringify(valores)}
      onSubmit={(e) => {
        e.preventDefault()
        const fd = new FormData(e.currentTarget)
        const novos: Record<string, string> = {}
        campos.forEach((c) => (novos[c.nome] = String(fd.get(c.nome) ?? '').trim()))
        onAplicar(novos)
      }}
    >
      {campos.map((c) => (
        <label key={c.nome}>
          <span>{c.rotulo}</span>
          {c.tipo === 'select' ? (
            <select name={c.nome} defaultValue={valores[c.nome]}>
              <option value="">Todos</option>
              {c.opcoes?.map((o) => <option key={o.valor} value={o.valor}>{o.rotulo}</option>)}
            </select>
          ) : (
            <input name={c.nome} type={c.tipo ?? 'text'} defaultValue={valores[c.nome]} />
          )}
        </label>
      ))}
      <div className="filtros-acoes">
        <button type="submit">Filtrar</button>
        <button type="button" className="secundario" onClick={() => onAplicar({})}>Limpar</button>
        {extra}
      </div>
    </form>
  )
}
