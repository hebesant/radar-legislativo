import { cx } from '@/lib/cx'
import styles from './Tabs.module.css'

export interface TabItem<Id extends string> { id: Id; rotulo: string }

interface TabsProps<Id extends string> {
  abas: TabItem<Id>[]
  valor: Id
  onChange: (id: Id) => void
}

export function Tabs<Id extends string>({ abas, valor, onChange }: TabsProps<Id>) {
  return (
    <div className={styles.tabs} role="tablist">
      {abas.map((a) => (
        <button
          key={a.id}
          role="tab"
          type="button"
          aria-selected={valor === a.id}
          className={cx(styles.tab, valor === a.id && styles.active)}
          onClick={() => onChange(a.id)}
        >
          {a.rotulo}
        </button>
      ))}
    </div>
  )
}
