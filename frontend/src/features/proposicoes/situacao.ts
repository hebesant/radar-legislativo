import type { BadgeTone } from '@/components/ui'

/**
 * Converte a descrição de situação da Câmara (texto livre) em um tom visual.
 * Heurística simples — ajuste as expressões conforme o mapeamento de situações do grupo.
 */
export function situacaoTone(descricao: string | null): BadgeTone {
  if (!descricao) return 'neutral'
  const d = descricao.toLowerCase()
  if (/rejeit/.test(d)) return 'danger'
  if (/aprovad|transformad|sancionad/.test(d)) return 'success'
  if (/tramita|aguardando|pronta|an[áa]lise|aprecia|designa|recebimento|parecer/.test(d)) return 'warning'
  return 'neutral'
}

/**
 * Rótulo "PL 3287/2012". Proposições acessórias (pareceres, emendas…) chegam com
 * ano = 0; pelo contrato de dados, 0 não é exibido como ano convencional.
 */
export function rotuloProposicao(p: { sigla_tipo: string; numero: number | null; ano: number | null }): string {
  const base = `${p.sigla_tipo} ${p.numero ?? '—'}`
  if (p.ano === 0) return base
  return `${base}/${p.ano ?? '—'}`
}
