import { Button } from './Button'
import { ChevronLeft, ChevronRight } from './icons'
import styles from './Pagination.module.css'

interface PaginationProps {
  pagina: number
  total: number
  porPagina: number
  onChange: (pagina: number) => void
}

export function Pagination({ pagina, total, porPagina, onChange }: PaginationProps) {
  const paginas = Math.max(1, Math.ceil(total / porPagina))
  if (paginas <= 1) return null
  return (
    <nav className={styles.nav} aria-label="Paginação">
      <Button variant="outline" size="sm" disabled={pagina <= 1} onClick={() => onChange(pagina - 1)}><ChevronLeft size={16} />Anterior</Button>
      <span className={styles.info}>Página {pagina} de {paginas} · {total.toLocaleString('pt-BR')} registros</span>
      <Button variant="outline" size="sm" disabled={pagina >= paginas} onClick={() => onChange(pagina + 1)}>Próxima<ChevronRight size={16} /></Button>
    </nav>
  )
}
