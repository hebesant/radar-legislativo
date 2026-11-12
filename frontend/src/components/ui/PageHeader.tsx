import type { ReactNode } from 'react'
import styles from './PageHeader.module.css'

export function PageHeader({ titulo, descricao, acoes }: { titulo: string; descricao?: string; acoes?: ReactNode }) {
  return (
    <header className={styles.header}>
      <div>
        <h1 className={styles.title}>{titulo}</h1>
        {descricao && <p className={styles.description}>{descricao}</p>}
      </div>
      {acoes}
    </header>
  )
}
