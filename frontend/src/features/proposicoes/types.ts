import type { ParlamentarResumo } from '@/features/parlamentares/types'

export interface Tema { cod: number; nome: string | null }

export interface ProposicaoResumo {
  id: number
  sigla_tipo: string
  numero: number | null
  ano: number | null
  ementa: string | null
  data_apresentacao: string | null
  data_apresentacao_original: string | null
  cod_situacao: number | null
  descricao_situacao: string | null
}
export interface ProposicaoAutor {
  ordem_assinatura: number | null
  nome: string | null
  tipo: string | null
  proponente: boolean | null
  parlamentar: ParlamentarResumo | null
}
export interface ProposicaoDetalhe extends ProposicaoResumo {
  descricao_tipo: string | null
  ementa_detalhada: string | null
  keywords: string | null
  url_inteiro_teor: string | null
  temas: { cod: number; nome: string | null; relevancia: number | null }[]
  autores: ProposicaoAutor[]
}
export interface Tramitacao {
  sequencia: number
  data_hora: string | null
  data_hora_original: string | null
  sigla_orgao: string | null
  descricao_tramitacao: string | null
  descricao_situacao: string | null
  despacho: string | null
  regime: string | null
  ultimo_relator: ParlamentarResumo | null
}
/** GET /proposicoes/tipos/ — siglas presentes na base (lista sem paginação). */
export interface ProposicaoTipo { sigla_tipo: string; descricao_tipo: string | null; total: number }
