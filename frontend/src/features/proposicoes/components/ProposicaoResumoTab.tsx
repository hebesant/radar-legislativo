import { Link } from 'react-router-dom'
import { Badge, Card, DetailList } from '@/components/ui'
import { dataDaFonte, formatarData, texto } from '@/lib/format'
import type { ProposicaoDetalhe } from '../types'
import { SituacaoBadge } from './SituacaoBadge'

export function ProposicaoResumoTab({ proposicao: p }: { proposicao: ProposicaoDetalhe }) {
  return (
    <Card>
      <p>{texto(p.ementa)}</p>
      {p.ementa_detalhada && <p style={{ color: 'var(--color-muted)', marginTop: 'var(--space-2)' }}>{p.ementa_detalhada}</p>}
      <div style={{ marginTop: 'var(--space-4)' }}>
        <DetailList itens={[
          { rotulo: 'Situação', valor: <SituacaoBadge descricao={p.descricao_situacao} /> },
          { rotulo: 'Apresentação', valor: formatarData(dataDaFonte(p.data_apresentacao, p.data_apresentacao_original)) },
          { rotulo: 'Palavras-chave', valor: texto(p.keywords) },
          { rotulo: 'Temas', valor: p.temas.length ? p.temas.map((t) => <Badge key={t.cod} tone="info">{texto(t.nome)}</Badge>) : '—' },
          {
            rotulo: 'Autores',
            valor: p.autores.length
              ? p.autores.map((a, i) => (
                  <div key={i}>{a.parlamentar ? <Link to={`/parlamentares/${a.parlamentar.id}`}>{texto(a.nome)}</Link> : texto(a.nome)}</div>
                ))
              : '—',
          },
          ...(p.url_inteiro_teor
            ? [{ rotulo: 'Inteiro teor', valor: <a href={p.url_inteiro_teor} target="_blank" rel="noreferrer">Abrir documento</a> }]
            : []),
        ]} />
      </div>
    </Card>
  )
}
