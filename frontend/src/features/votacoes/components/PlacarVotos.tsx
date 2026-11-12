import { Card } from '@/components/ui'
import { cx } from '@/lib/cx'
import type { PlacarItem } from '../types'
import styles from './PlacarVotos.module.css'

function classePorVoto(tipo: string) {
  const t = tipo.toLowerCase()
  if (t === 'sim') return styles.sim
  if (t === 'não' || t === 'nao') return styles.nao
  return undefined
}

export function PlacarVotos({ placar }: { placar: PlacarItem[] }) {
  const maior = Math.max(1, ...placar.map((p) => p.total))
  return (
    <Card>
      <h2 style={{ fontSize: '1.1rem', marginBottom: 'var(--space-3)' }}>Placar</h2>
      {placar.length === 0 && <p style={{ color: 'var(--color-muted)' }}>Sem votos coletados.</p>}
      {placar.map((p) => (
        <div key={p.tipo_voto} className={styles.linha}>
          <span>{p.tipo_voto}</span>
          <div className={styles.barra}>
            <div className={cx(styles.preenchimento, classePorVoto(p.tipo_voto))} style={{ width: `${(p.total / maior) * 100}%` }} />
          </div>
          <span className={styles.total}>{p.total}</span>
        </div>
      ))}
    </Card>
  )
}
