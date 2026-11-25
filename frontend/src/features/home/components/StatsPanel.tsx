import { SectionHeader, StatCard } from '@/components/ui'
import { useApi } from '@/hooks/useApi'
import { formatarNumero } from '@/lib/format'
import type { Estatisticas } from '../types'
import styles from './StatsPanel.module.css'

export function StatsPanel() {
  const { data, loading, error } = useApi<Estatisticas>('/estatisticas/')
  const valor = (n: number | undefined) => (loading ? '…' : error || n === undefined ? '—' : formatarNumero(n))
  return (
    <section>
      <SectionHeader titulo="Números gerais" />
      <div className={styles.grid}>
        <StatCard valor={valor(data?.proposicoes)} rotulo="Proposições" detalhe="Na base coletada" to="/proposicoes" />
        <StatCard valor={valor(data?.parlamentares)} rotulo="Parlamentares" detalhe="Com cadastro" to="/parlamentares" />
        <StatCard valor={valor(data?.votacoes)} rotulo="Votações" detalhe="Plenário e comissões" to="/votacoes" />
        <StatCard valor={valor(data?.partidos)} rotulo="Partidos" detalhe="Registrados" to="/partidos" />
      </div>
    </section>
  )
}
