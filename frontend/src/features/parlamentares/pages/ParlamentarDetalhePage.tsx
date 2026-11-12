import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { Card, DetailList, ErrorState, LoadingState, PageHeader, Tabs } from '@/components/ui'
import { texto } from '@/lib/format'
import { ParlamentarHistoricoTab, ParlamentarProposicoesTab, ParlamentarVotosTab } from '../components'
import { useParlamentar } from '../hooks'
import styles from './ParlamentarDetalhePage.module.css'

type Aba = 'historico' | 'votos' | 'proposicoes'
const ABAS = [
  { id: 'historico', rotulo: 'Histórico' },
  { id: 'votos', rotulo: 'Votos' },
  { id: 'proposicoes', rotulo: 'Proposições' },
] as const satisfies readonly { id: Aba; rotulo: string }[]

export function ParlamentarDetalhePage() {
  const { id } = useParams()
  const [aba, setAba] = useState<Aba>('historico')
  const { data: p, loading, error } = useParlamentar(id)

  if (loading) return <LoadingState />
  if (error) return <ErrorState erro={error} />
  if (!p) return null

  return (
    <>
      <PageHeader titulo={texto(p.nome)} descricao={p.nome_civil ?? undefined} />
      <Card className={styles.topo}>
        {p.url_foto && <img className={styles.foto} src={p.url_foto} alt="" />}
        <DetailList itens={[
          { rotulo: 'E-mail', valor: texto(p.email) },
          { rotulo: 'Legislaturas', valor: p.legislaturas.join(', ') || '—' },
        ]} />
      </Card>
      <Tabs abas={[...ABAS]} valor={aba} onChange={setAba} />
      {aba === 'historico' && <ParlamentarHistoricoTab id={p.id} />}
      {aba === 'votos' && <ParlamentarVotosTab id={p.id} />}
      {aba === 'proposicoes' && <ParlamentarProposicoesTab id={p.id} />}
    </>
  )
}
