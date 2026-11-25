import { SectionHeader, StatCard } from '@/components/ui'
import { useApi } from '@/hooks/useApi'
import { totalDe } from '@/lib/api/types'
import type { Pagina } from '@/lib/api/types'
import { formatarNumero } from '@/lib/format'
import styles from './StatsPanel.module.css'

function Contador({ rotulo, detalhe, path, to }: { rotulo: string; detalhe: string; path: string; to?: string }) {
  const { data, loading, error } = useApi<Pagina<unknown>>(path, { itens: 1 })
  const valor = loading ? '…' : error ? '—' : formatarNumero(totalDe(data))
  return <StatCard valor={valor} rotulo={rotulo} detalhe={detalhe} to={to} />
}

export function StatsPanel() {
  return (
    <section>
      <SectionHeader titulo="Números gerais" />
      <div className={styles.grid}>
        <Contador rotulo="Proposições" detalhe="Na base coletada" path="/proposicoes/" to="/proposicoes" />
        <Contador rotulo="Parlamentares" detalhe="Com cadastro" path="/parlamentares/" to="/parlamentares" />
        <Contador rotulo="Votações" detalhe="Plenário e comissões" path="/votacoes/" to="/votacoes" />
        <Contador rotulo="Partidos" detalhe="Registrados" path="/partidos/" to="/partidos" />
      </div>
    </section>
  )
}
