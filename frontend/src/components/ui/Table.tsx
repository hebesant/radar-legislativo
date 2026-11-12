import type { ReactNode } from 'react'
import styles from './Table.module.css'

export interface Coluna<T> {
  titulo: string
  render: (linha: T) => ReactNode
  /** Coluna larga (ex.: texto longo). */
  largo?: boolean
}

interface TableProps<T> {
  colunas: Coluna<T>[]
  linhas: T[]
  chave: (linha: T) => string | number
}

export function Table<T>({ colunas, linhas, chave }: TableProps<T>) {
  return (
    <div className={styles.wrap}>
      <table className={styles.table}>
        <thead>
          <tr>{colunas.map((c) => <th key={c.titulo} className={c.largo ? styles.largo : undefined}>{c.titulo}</th>)}</tr>
        </thead>
        <tbody>
          {linhas.map((l) => (
            <tr key={chave(l)}>
              {colunas.map((c) => <td key={c.titulo} className={c.largo ? styles.largo : undefined}>{c.render(l)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
