// Tipos baseados nos serializers da API (branch Ferrari). Ajuste conforme o backend evoluir.

export interface Legislatura { id: number; data_inicio: string | null; data_fim: string | null }
export interface Partido { id: number; sigla: string; nome: string | null; url_logo: string | null }
export interface Tema { cod: number; nome: string | null }

export interface ParlamentarResumo { id: number; nome: string | null; url_foto: string | null }
export interface Parlamentar extends ParlamentarResumo { nome_civil: string | null; email: string | null }
export interface ParlamentarDetalhe extends Parlamentar { legislaturas: number[] }
export interface ParlamentarHistorico {
  id: number
  legislatura: number
  data_hora: string | null
  data_hora_original: string | null
  partido: number | null
  sigla_partido: string | null
  sigla_uf: string | null
  nome: string | null
  nome_eleitoral: string | null
  situacao: string | null
  condicao_eleitoral: string | null
  descricao_status: string | null
}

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

export interface VotacaoResumo {
  id: string
  data: string | null
  sigla_orgao: string | null
  descricao: string | null
  aprovacao: boolean | null
}
export interface VotacaoDaProposicao extends VotacaoResumo { objeto_possivel: boolean; afetada: boolean }
export interface VotacaoDetalhe extends VotacaoResumo {
  data_hora_registro: string | null
  efeitos_registrados: unknown
  objetos_possiveis: ProposicaoResumo[]
  proposicoes_afetadas: ProposicaoResumo[]
  placar: { tipo_voto: string; total: number }[]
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
