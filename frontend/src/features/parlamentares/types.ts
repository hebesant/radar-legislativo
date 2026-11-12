export interface Legislatura { id: number; data_inicio: string | null; data_fim: string | null }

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
