import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from 'react'
import { cx } from '@/lib/cx'
import styles from './Field.module.css'

function Wrapper({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className={styles.field}>
      <span className={styles.label}>{label}</span>
      {children}
    </label>
  )
}

export function TextField({ label, className, ...rest }: InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  return <Wrapper label={label}><input className={cx(styles.control, className)} {...rest} /></Wrapper>
}

export interface Opcao { valor: string; rotulo: string }

export function SelectField({ label, opcoes, className, ...rest }: SelectHTMLAttributes<HTMLSelectElement> & { label: string; opcoes: Opcao[] }) {
  return (
    <Wrapper label={label}>
      <select className={cx(styles.control, className)} {...rest}>
        <option value="">Todos</option>
        {opcoes.map((o) => <option key={o.valor} value={o.valor}>{o.rotulo}</option>)}
      </select>
    </Wrapper>
  )
}
