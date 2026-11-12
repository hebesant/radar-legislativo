interface Props {
  pagina: number
  total: number
  porPagina: number
  onChange: (pagina: number) => void
}

export function Paginacao({ pagina, total, porPagina, onChange }: Props) {
  const paginas = Math.max(1, Math.ceil(total / porPagina))
  if (paginas <= 1) return null
  return (
    <nav className="paginacao" aria-label="Paginação">
      <button disabled={pagina <= 1} onClick={() => onChange(pagina - 1)}>← Anterior</button>
      <span>Página {pagina} de {paginas} · {total.toLocaleString('pt-BR')} registros</span>
      <button disabled={pagina >= paginas} onClick={() => onChange(pagina + 1)}>Próxima →</button>
    </nav>
  )
}
