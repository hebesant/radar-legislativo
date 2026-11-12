import { useSearchParams } from 'react-router-dom'

/** Lê/grava filtros e a página na URL (?q=...&pagina=2). Aplicar filtros volta à página 1. */
export function useFiltros(campos: string[]) {
  const [params, setParams] = useSearchParams()
  const valores: Record<string, string> = {}
  campos.forEach((c) => (valores[c] = params.get(c) ?? ''))
  const pagina = Math.max(1, Number(params.get('pagina')) || 1)

  const aplicar = (novos: Record<string, string>) => {
    const next = new URLSearchParams()
    Object.entries(novos).forEach(([k, v]) => v && next.set(k, v))
    setParams(next)
  }
  const irParaPagina = (p: number) => {
    const next = new URLSearchParams(params)
    next.set('pagina', String(p))
    setParams(next)
  }
  return { valores, pagina, aplicar, irParaPagina }
}
