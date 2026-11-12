import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { ErrorState, LoadingState, PageHeader, Tabs } from '@/components/ui'
import { ProposicaoResumoTab, RelacionadasTab, TramitacoesTab, VotacoesDaProposicaoTab } from '../components'
import { useProposicao } from '../hooks'
import { rotuloProposicao } from '../situacao'

type Aba = 'resumo' | 'tramitacoes' | 'votacoes' | 'relacionadas'
const ABAS = [
  { id: 'resumo', rotulo: 'Resumo' },
  { id: 'tramitacoes', rotulo: 'Tramitações' },
  { id: 'votacoes', rotulo: 'Votações' },
  { id: 'relacionadas', rotulo: 'Relacionadas' },
] as const satisfies readonly { id: Aba; rotulo: string }[]

export function ProposicaoDetalhePage() {
  const { id } = useParams()
  const [aba, setAba] = useState<Aba>('resumo')
  const { data: p, loading, error } = useProposicao(id)

  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  if (!p) return null

  return (
    <>
      <PageHeader titulo={rotuloProposicao(p)} descricao={p.descricao_tipo ?? undefined} />
      <Tabs abas={[...ABAS]} valor={aba} onChange={setAba} />
      {aba === 'resumo' && <ProposicaoResumoTab proposicao={p} />}
      {aba === 'tramitacoes' && <TramitacoesTab id={p.id} />}
      {aba === 'votacoes' && <VotacoesDaProposicaoTab id={p.id} />}
      {aba === 'relacionadas' && <RelacionadasTab id={p.id} />}
    </>
  )
}
