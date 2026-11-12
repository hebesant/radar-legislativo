import type { HTMLAttributes } from 'react'
import { Link } from 'react-router-dom'
import { cx } from '@/lib/cx'
import styles from './Card.module.css'

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  /** Quando informado, o card inteiro vira um link. */
  to?: string
  padded?: boolean
}

export function Card({ to, padded = true, className, children, ...rest }: CardProps) {
  const classes = cx(styles.card, padded && styles.padded, to && styles.interactive, className)
  if (to) return <Link to={to} className={classes}>{children}</Link>
  return <div className={classes} {...rest}>{children}</div>
}
