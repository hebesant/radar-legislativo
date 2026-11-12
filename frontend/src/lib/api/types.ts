/** Resposta paginada padrão do DRF (?pagina=N&itens=M, máx. 100). */
export interface Pagina<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export type Params = Record<string, string | number | boolean | undefined | null>

/** Itens de uma resposta que pode vir paginada ou como lista simples. */
export function itensDe<T>(d: Pagina<T> | T[] | null | undefined): T[] {
  if (!d) return []
  return Array.isArray(d) ? d : d.results
}

export function totalDe<T>(d: Pagina<T> | T[] | null | undefined): number {
  if (!d) return 0
  return Array.isArray(d) ? d.length : d.count
}
