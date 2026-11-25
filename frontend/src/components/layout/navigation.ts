export interface NavItem { to: string; rotulo: string; end?: boolean }

/** Itens do menu principal (header, menu mobile e rodapé). */
export const NAV_ITEMS: NavItem[] = [
  { to: '/', rotulo: 'Início', end: true },
  { to: '/proposicoes', rotulo: 'Proposições' },
  { to: '/parlamentares', rotulo: 'Parlamentares' },
  { to: '/partidos', rotulo: 'Partidos' },
  { to: '/votacoes', rotulo: 'Votações' },
]
