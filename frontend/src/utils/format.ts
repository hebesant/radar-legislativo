/** Formata datas ISO (ou "AAAA-MM-DD") para pt-BR. Retorna "—" quando vazio. */
export function data(valor: string | null | undefined): string {
  if (!valor) return '—'
  const d = new Date(valor.length === 10 ? `${valor}T00:00:00` : valor)
  return Number.isNaN(d.getTime()) ? valor : d.toLocaleDateString('pt-BR')
}

export function dataHora(valor: string | null | undefined): string {
  if (!valor) return '—'
  const d = new Date(valor)
  return Number.isNaN(d.getTime()) ? valor : d.toLocaleString('pt-BR')
}

export function texto(valor: string | number | null | undefined): string {
  return valor === null || valor === undefined || valor === '' ? '—' : String(valor)
}

export function rotuloProposicao(p: { sigla_tipo: string; numero: number | null; ano: number | null }) {
  return `${p.sigla_tipo} ${texto(p.numero)}/${texto(p.ano)}`
}
