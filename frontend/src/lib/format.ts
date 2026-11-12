/** Formata datas ISO (ou "AAAA-MM-DD") para pt-BR. Retorna "—" quando vazio. */
export function formatarData(valor: string | null | undefined): string {
  if (!valor) return '—'
  const d = new Date(valor.length === 10 ? `${valor}T00:00:00` : valor)
  return Number.isNaN(d.getTime()) ? valor : d.toLocaleDateString('pt-BR')
}

export function formatarDataHora(valor: string | null | undefined): string {
  if (!valor) return '—'
  const d = new Date(valor)
  return Number.isNaN(d.getTime()) ? valor : d.toLocaleString('pt-BR')
}

export function formatarNumero(valor: number): string {
  return valor.toLocaleString('pt-BR')
}

/** Texto ou "—" quando vazio. */
export function texto(valor: string | number | null | undefined): string {
  return valor === null || valor === undefined || valor === '' ? '—' : String(valor)
}
