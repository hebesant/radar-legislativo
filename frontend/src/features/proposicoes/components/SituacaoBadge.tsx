import { Badge } from '@/components/ui'
import { situacaoTone } from '../situacao'

export function SituacaoBadge({ descricao }: { descricao: string | null }) {
  if (!descricao) return null
  const tone = situacaoTone(descricao)
  const rotulo = tone === 'warning' ? 'Em tramitação' : descricao
  return <Badge tone={tone} title={descricao}>{rotulo}</Badge>
}
