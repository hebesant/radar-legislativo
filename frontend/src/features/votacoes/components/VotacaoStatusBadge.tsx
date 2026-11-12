import { Badge } from '@/components/ui'

/** Resultado da votação. `null` = não informado pela fonte (não é rejeição). */
export function VotacaoStatusBadge({ aprovacao }: { aprovacao: boolean | null }) {
  if (aprovacao === null) return <Badge tone="neutral">Não informado</Badge>
  return aprovacao ? <Badge tone="success">Aprovada</Badge> : <Badge tone="danger">Rejeitada</Badge>
}
