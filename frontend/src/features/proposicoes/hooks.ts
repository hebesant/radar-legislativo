import { useApi } from '@/hooks/useApi'
import type { Pagina, Params } from '@/lib/api/types'
import type { VotacaoDaProposicao } from '@/features/votacoes/types'
import type { ProposicaoDetalhe, ProposicaoResumo, ProposicaoTipo, Tema, Tramitacao } from './types'

export const useProposicoes = (params: Params) => useApi<Pagina<ProposicaoResumo>>('/proposicoes/', params)
export const useProposicao = (id?: string) => useApi<ProposicaoDetalhe>(id ? `/proposicoes/${id}/` : null)
export const useTramitacoes = (id: number) => useApi<Pagina<Tramitacao>>(`/proposicoes/${id}/tramitacoes/`, {
  itens: 100,
  // A sequência da Câmara tem lacunas e não segue a ordem cronológica (docs, seção 3).
  ordering: 'data_hora',
})
export const useVotacoesDaProposicao = (id: number) => useApi<Pagina<VotacaoDaProposicao>>(`/proposicoes/${id}/votacoes/`)
export const useRelacionadas = (id: number) => useApi<Pagina<ProposicaoResumo>>(`/proposicoes/${id}/relacionadas/`)
export const useTemas = () => useApi<Pagina<Tema>>('/temas/', { itens: 100 })
export const useTiposDeProposicao = () => useApi<ProposicaoTipo[]>('/proposicoes/tipos/')
