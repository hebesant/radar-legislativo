// Cliente HTTP da API do Radar Legislativo (Django REST, somente leitura, leitura pública).
// Contrato: backend/README.md (branch Ferrari). A API precisa estar com API_LEITURA_PUBLICA=true.
import type { Params } from './types'

const BASE_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api'

/** Formato de erro padronizado da API. */
export class ApiError extends Error {
  status: number
  codigo: string
  detalhes?: Record<string, string[]>

  constructor(status: number, codigo: string, mensagem: string, detalhes?: Record<string, string[]>) {
    super(mensagem)
    this.status = status
    this.codigo = codigo
    this.detalhes = detalhes
  }
}

function montarUrl(path: string, params?: Params) {
  const u = new URL(`${BASE_URL}${path}`, window.location.origin)
  Object.entries(params ?? {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') u.searchParams.set(k, String(v))
  })
  return u.toString()
}

export async function apiGet<T>(path: string, params?: Params): Promise<T> {
  const res = await fetch(montarUrl(path, params), { headers: { Accept: 'application/json' } })
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    const e = body?.erro
    throw new ApiError(res.status, e?.codigo ?? 'erro_desconhecido', e?.mensagem ?? res.statusText, e?.detalhes)
  }
  return (await res.json()) as T
}
