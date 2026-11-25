import { useState, type ReactNode } from 'react'
import styles from './Table.module.css'

export interface Coluna<T> {
  titulo: string
  render: (linha: T) => ReactNode
  /** Coluna larga (ex.: texto longo). */
  largo?: boolean
  /** Campo de ordenação a passar ao backend via ?ordering=<campo>. Omita para colunas não ordenáveis. */
  ordenarPor?: string
}

interface TableProps<T> {
  colunas: Coluna<T>[]
  linhas: T[]
  /** Chave React da linha; recebe também o índice para linhas sem identificador único. */
  chave: (linha: T, indice: number) => string | number
  /** Valor atual de ordering (ex.: '-data'). Controlado externamente quando fornecido. */
  ordering?: string
  /** Chamado quando o usuário clica num cabeçalho ordenável. Recebe o novo valor de ordering. */
  onOrdering?: (ordering: string) => void
}

function IconeOrdem({ ativa, desc }: { ativa: boolean; desc: boolean }) {
  if (!ativa) return <span className={styles.sortIcon} aria-hidden>⇅</span>
  return <span className={styles.sortIcon} aria-hidden>{desc ? '↓' : '↑'}</span>
}

export function Table<T>({ colunas, linhas, chave, ordering: orderingExterno, onOrdering }: TableProps<T>) {
  const [orderingInterno, setOrderingInterno] = useState<string>('')

  // Se o pai controla o ordering, usa o externo; senão usa o interno (modo standalone).
  const ordering = orderingExterno !== undefined ? orderingExterno : orderingInterno
  const setOrdering = onOrdering ?? setOrderingInterno

  function handleSort(campo: string) {
    if (ordering === campo) {
      setOrdering(`-${campo}`)
    } else if (ordering === `-${campo}`) {
      setOrdering('')
    } else {
      setOrdering(campo)
    }
  }

  return (
    <div className={styles.wrap}>
      <table className={styles.table}>
        <thead>
          <tr>
            {colunas.map((c) => {
              const ordenavel = !!c.ordenarPor
              const ativa = !!c.ordenarPor && (ordering === c.ordenarPor || ordering === `-${c.ordenarPor}`)
              const desc = !!c.ordenarPor && ordering === `-${c.ordenarPor}`
              return (
                <th
                  key={c.titulo}
                  className={[c.largo ? styles.largo : undefined, ordenavel ? styles.sortable : undefined].filter(Boolean).join(' ') || undefined}
                  onClick={ordenavel ? () => handleSort(c.ordenarPor!) : undefined}
                  aria-sort={ativa ? (desc ? 'descending' : 'ascending') : undefined}
                >
                  {c.titulo}
                  {ordenavel && <IconeOrdem ativa={ativa} desc={desc} />}
                </th>
              )
            })}
          </tr>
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
