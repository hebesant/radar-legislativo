import { Link } from 'react-router-dom'
import { Card } from '@/components/ui'
import { texto } from '@/lib/format'
import { rotuloProposicao } from '@/features/proposicoes/components'
import type { ProposicaoResumo } from '@/features/proposicoes/types'

export function ListaProposicoes({ titulo, proposicoes }: { titulo: string; proposicoes: ProposicaoResumo[] }) {
  if (!proposicoes.length) return null
  return (
    <Card>
      <h2 style={{ fontSize: '1.1rem', marginBottom: 'var(--space-3)' }}>{titulo}</h2>
      <ul style={{ paddingLeft: '1.2rem', display: 'grid', gap: 'var(--space-2)' }}>
        {proposicoes.map((p) => (
          <li key={p.id}>
            <Link to={`/proposicoes/${p.id}`}>{rotuloProposicao(p)}</Link>
            <span style={{ color: 'var(--color-muted)' }}> — {texto(p.ementa)}</span>
          </li>
        ))}
      </ul>
    </Card>
  )
}
