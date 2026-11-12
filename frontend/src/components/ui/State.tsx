import { ApiError } from '@/lib/api/client'
import styles from './State.module.css'

export function LoadingState({ texto = 'Carregando…' }: { texto?: string }) {
  return (
    <div className={styles.state} role="status">
      <div className={styles.spinner} aria-hidden="true" />
      {texto}
    </div>
  )
}

export function ErrorState({ erro }: { erro: Error }) {
  const detalhe = erro instanceof ApiError ? `${erro.status} · ${erro.codigo}` : ''
  return (
    <div className={`${styles.state} ${styles.erro}`} role="alert">
      <strong>Não foi possível carregar os dados.</strong>
      <span>{erro.message}</span>
      {detalhe && <small>{detalhe}</small>}
    </div>
  )
}

export function EmptyState({ texto = 'Nenhum resultado encontrado.' }: { texto?: string }) {
  return <p className={styles.state}>{texto}</p>
}
