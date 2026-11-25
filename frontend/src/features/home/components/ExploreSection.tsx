import { Card, SectionHeader, icons } from '@/components/ui'
import styles from './ExploreSection.module.css'

const ATALHOS = [
  { to: '/proposicoes', titulo: 'Proposições', texto: 'PLs, PECs, PLPs e MPVs com tramitação, autores e votações.', Icone: icons.FileText },
  { to: '/parlamentares', titulo: 'Parlamentares', texto: 'Histórico partidário, votos e autoria de cada deputado.', Icone: icons.Users },
  { to: '/partidos', titulo: 'Partidos', texto: 'Siglas registradas e parlamentares vinculados a cada partido.', Icone: icons.Landmark },
  { to: '/votacoes', titulo: 'Votações', texto: 'Placar, resultado e votos individuais em plenário e comissões.', Icone: icons.Trophy },
]

export function ExploreSection() {
  return (
    <section>
      <SectionHeader titulo="Explore" />
      <div className={styles.grid}>
        {ATALHOS.map(({ to, titulo, texto, Icone }) => (
          <Card key={to} to={to}>
            <span className={styles.icone}><Icone size={22} /></span>
            <h3 className={styles.titulo}>{titulo}</h3>
            <p className={styles.texto}>{texto}</p>
          </Card>
        ))}
      </div>
    </section>
  )
}
