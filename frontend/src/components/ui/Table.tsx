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
  /** Chave React da linha; recebe também o índice para linhas sem identificador único. */
  chave: (linha: T, indice: number) => string | number
}

export function Table<T>({ colunas, linhas, chave }: TableProps<T>) {
  return (
    <div className={styles.wrap}>
      <table className={styles.table}>
        <thead>
          <tr>{colunas.map((c) => <th key={c.titulo} className={c.largo ? styles.largo : undefined}>{c.titulo}</th>)}</tr>
        </thead>
        <tbody>
          {linhas.map((l, i) => (
            <tr key={chave(l, i)}>
              {colunas.map((c) => <td key={c.titulo} className={c.largo ? styles.largo : undefined}>{c.render(l)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
