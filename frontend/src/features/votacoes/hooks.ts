import { useApi } from '@/hooks/useApi'
import type { Pagina, Params } from '@/lib/api/types'
import type { VotacaoDetalhe, VotacaoResumo, Voto } from './types'

export const useVotacoes = (params: Params) => useApi<Pagina<VotacaoResumo>>('/votacoes/', params)
export const useVotacao = (id?: string) => useApi<VotacaoDetalhe>(id ? `/votacoes/${id}/` : null)
export const useVotosDaVotacao = (id: string | undefined, params: Params) => useApi<Pagina<Voto>>(id ? `/votacoes/${id}/votos/` : null, params)
