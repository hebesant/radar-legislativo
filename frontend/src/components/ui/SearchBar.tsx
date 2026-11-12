import { useState } from 'react'
import type { FormEvent } from 'react'
import { cx } from '@/lib/cx'
import { Search } from './icons'
import styles from './SearchBar.module.css'

interface SearchBarProps {
  placeholder?: string
  size?: 'md' | 'lg'
  defaultValue?: string
  className?: string
  onSearch: (termo: string) => void
}

/** Campo de busca em formato de pílula. Apresentacional: quem usa decide o que fazer com o termo. */
export function SearchBar({ placeholder = 'Buscar…', size = 'md', defaultValue = '', className, onSearch }: SearchBarProps) {
  const [termo, setTermo] = useState(defaultValue)
  const enviar = (e: FormEvent) => {
    e.preventDefault()
    onSearch(termo.trim())
  }
  return (
    <form className={cx(styles.form, size === 'lg' && styles.lg, className)} role="search" onSubmit={enviar}>
      <input
        className={styles.input}
        type="search"
        value={termo}
        onChange={(e) => setTermo(e.target.value)}
        placeholder={placeholder}
        aria-label={placeholder}
      />
      <button className={styles.button} type="submit" aria-label="Buscar"><Search size={size === 'lg' ? 20 : 17} /></button>
    </form>
  )
}
