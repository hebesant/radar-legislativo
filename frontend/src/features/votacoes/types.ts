import type { ParlamentarResumo } from '@/features/parlamentares/types'
import type { ProposicaoResumo } from '@/features/proposicoes/types'

export interface VotacaoResumo {
  id: string
  data: string | null
  sigla_orgao: string | null
  descricao: string | null
  /** null NÃO significa rejeição: a fonte não informou. */
  aprovacao: boolean | null
}
export interface VotacaoDaProposicao extends VotacaoResumo { objeto_possivel: boolean; afetada: boolean }
export interface PlacarItem { tipo_voto: string; total: number }
export interface VotacaoDetalhe extends VotacaoResumo {
  data_hora_registro: string | null
  efeitos_registrados: unknown
  objetos_possiveis: ProposicaoResumo[]
  proposicoes_afetadas: ProposicaoResumo[]
  placar: PlacarItem[]
}
export interface Voto {
  tipo_voto: string | null
  data_registro_voto: string | null
  parlamentar: ParlamentarResumo | null
  nome_parlamentar: string | null
  sigla_partido: string | null
  sigla_uf: string | null
}
export interface VotoDoParlamentar {
  votacao: VotacaoResumo
  tipo_voto: string | null
  data_registro_voto: string | null
  sigla_partido: string | null
  sigla_uf: string | null
}
