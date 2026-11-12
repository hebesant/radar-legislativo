import { useEffect, useState } from 'react'
import { api } from '../services/api'
import type { Params } from '../services/api'
import type { Pagina } from '../services/api'

interface Estado<T> { key: string; data: T | null; error: Error | null }

/** GET com estado de loading/erro. Passe `null` em `path` para não buscar. */
export function useApi<T>(path: string | null, params?: Params) {
  const key = path ? `${path}?${JSON.stringify(params ?? {})}` : ''
  const [estado, setEstado] = useState<Estado<T>>({ key: '', data: null, error: null })

  useEffect(() => {
    if (!path) return
    let cancelado = false
    api
      .get<T>(path, params)
      .then((data) => !cancelado && setEstado({ key, data, error: null }))
      .catch((error: Error) => !cancelado && setEstado({ key, data: null, error }))
    return () => {
      cancelado = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])

  const atual = estado.key === key
  return {
    data: atual ? estado.data : null,
    error: atual ? estado.error : null,
    loading: !!path && !atual,
  }
}

/** Normaliza respostas que podem vir paginadas ou como lista simples. */
export function itens<T>(d: Pagina<T> | T[] | null): T[] {
  if (!d) return []
  return Array.isArray(d) ? d : d.results
}
export function total<T>(d: Pagina<T> | T[] | null): number {
  if (!d) return 0
  return Array.isArray(d) ? d.length : d.count
}
