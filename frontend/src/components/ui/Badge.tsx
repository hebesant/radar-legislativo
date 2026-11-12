import type { ReactNode } from 'react'
import { cx } from '@/lib/cx'
import styles from './Badge.module.css'

export type BadgeTone = 'success' | 'danger' | 'warning' | 'neutral' | 'info'

export function Badge({ tone = 'neutral', children, title }: { tone?: BadgeTone; children: ReactNode; title?: string }) {
  return <span className={cx(styles.badge, styles[tone])} title={title}>{children}</span>
}
