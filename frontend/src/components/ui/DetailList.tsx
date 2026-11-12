import type { ReactNode } from 'react'
import styles from './DetailList.module.css'

export function DetailList({ itens }: { itens: { rotulo: string; valor: ReactNode }[] }) {
  return (
    <dl className={styles.list}>
      {itens.map((i) => (
        <div key={i.rotulo} style={{ display: 'contents' }}>
          <dt className={styles.term}>{i.rotulo}</dt>
          <dd className={styles.def}>{i.valor}</dd>
        </div>
      ))}
    </dl>
  )
}
