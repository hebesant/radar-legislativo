import { Link } from 'react-router-dom'
import { ArrowRight } from './icons'
import styles from './SectionHeader.module.css'

interface SectionHeaderProps {
  titulo: string
  /** Link opcional à direita (ex.: "Ver todas"). */
  linkPara?: string
  linkRotulo?: string
}

export function SectionHeader({ titulo, linkPara, linkRotulo = 'Ver todas' }: SectionHeaderProps) {
  return (
    <div className={styles.header}>
      <h2 className={styles.title}>{titulo}</h2>
      {linkPara && <Link to={linkPara} className={styles.link}>{linkRotulo}<ArrowRight size={15} /></Link>}
    </div>
  )
}
