import { useApi } from '@/hooks/useApi'
import type { Pagina, Params } from '@/lib/api/types'
import type { Partido } from './types'

export const usePartidos = (params?: Params) => useApi<Pagina<Partido>>('/partidos/', params)
export const usePartido = (id?: string) => useApi<Partido>(id ? `/partidos/${id}/` : null)
