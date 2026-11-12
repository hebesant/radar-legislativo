import { Link } from 'react-router-dom'
import { cx } from '@/lib/cx'
// Logo provisória: substitua src/assets/brand/logo-mark.svg pelo vetor final
// (ou troque este componente por <img src={logoCompleta} />).
import logoMark from '@/assets/brand/logo-mark.svg'
import styles from './Logo.module.css'

export function Logo({ size = 'md' }: { size?: 'md' | 'lg' }) {
  return (
    <Link to="/" className={cx(styles.logo, size === 'lg' && styles.lg)} aria-label="Radar Legislativo — página inicial">
      <img className={styles.mark} src={logoMark} alt="" />
      <span className={styles.wordmark}>Radar<br />Legislativo</span>
    </Link>
  )
}
