import { useApi } from '@/hooks/useApi'
import type { Pagina, Params } from '@/lib/api/types'
import type { VotoDoParlamentar } from '@/features/votacoes/types'
import type { ProposicaoResumo } from '@/features/proposicoes/types'
import type { Legislatura, Parlamentar, ParlamentarDetalhe, ParlamentarHistorico } from './types'

export const useParlamentares = (params: Params | null) => useApi<Pagina<Parlamentar>>(params ? '/parlamentares/' : null, params ?? undefined)
export const useParlamentar = (id?: string) => useApi<ParlamentarDetalhe>(id ? `/parlamentares/${id}/` : null)
export const useHistorico = (id: number) => useApi<Pagina<ParlamentarHistorico>>(`/parlamentares/${id}/historico/`, { itens: 100 })
export const useVotosDoParlamentar = (id: number, params?: Params) => useApi<Pagina<VotoDoParlamentar>>(`/parlamentares/${id}/votos/`, params)
export const useProposicoesDoParlamentar = (id: number) => useApi<Pagina<ProposicaoResumo>>(`/parlamentares/${id}/proposicoes/`, { itens: 50 })
export const useLegislaturas = () => useApi<Pagina<Legislatura>>('/legislaturas/', { itens: 100 })
