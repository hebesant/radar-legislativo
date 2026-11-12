// Cliente HTTP da API do Radar Legislativo (Django REST, somente leitura, leitura pública).
// Contrato: ver backend/README.md na branch Ferrari.
// A API precisa estar com API_LEITURA_PUBLICA=true (sem login).

const BASE_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api'

/** Resposta paginada padrão do DRF (?pagina=N&itens=M, máx. 100). */
export interface Pagina<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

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

export type Params = Record<string, string | number | boolean | undefined | null>

function url(path: string, params?: Params) {
  const u = new URL(`${BASE_URL}${path}`)
  Object.entries(params ?? {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') u.searchParams.set(k, String(v))
  })
  return u.toString()
}

async function request<T>(path: string, params?: Params): Promise<T> {
  const res = await fetch(url(path, params), { headers: { Accept: 'application/json' } })
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    const e = body?.erro
    throw new ApiError(res.status, e?.codigo ?? 'erro_desconhecido', e?.mensagem ?? res.statusText, e?.detalhes)
  }
  return (await res.json()) as T
}

export const api = {
  get: <T>(path: string, params?: Params) => request<T>(path, params),
  saude: () => request<unknown>('/saude/'),
}
