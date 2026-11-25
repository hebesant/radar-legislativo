/** GET /estatisticas/ — totais da base para o painel inicial. */
export interface Estatisticas {
  proposicoes: number
  parlamentares: number
  votacoes: number
  /** Somente votos correntes. */
  votos: number
  partidos: number
  temas: number
  legislaturas: number
  por_legislatura: { legislatura: number; parlamentares: number }[]
}
