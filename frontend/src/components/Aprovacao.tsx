/** aprovacao: null NÃO é rejeição — significa "não informado" pela fonte. */
export function Aprovacao({ valor }: { valor: boolean | null }) {
  if (valor === null) return <span className="badge neutro">Não informado</span>
  return valor ? <span className="badge ok">Aprovada</span> : <span className="badge nok">Rejeitada</span>
}
