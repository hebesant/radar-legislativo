import type { ReactNode } from 'react'

export interface Coluna<T> {
  titulo: string
  render: (linha: T) => ReactNode
  className?: string
}

export function Tabela<T>({ colunas, linhas, chave }: { colunas: Coluna<T>[]; linhas: T[]; chave: (l: T) => string | number }) {
  return (
    <div className="tabela-wrap">
      <table>
        <thead>
          <tr>{colunas.map((c) => <th key={c.titulo} className={c.className}>{c.titulo}</th>)}</tr>
        </thead>
        <tbody>
          {linhas.map((l) => (
            <tr key={chave(l)}>
              {colunas.map((c) => <td key={c.titulo} className={c.className}>{c.render(l)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
