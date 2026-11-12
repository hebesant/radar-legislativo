import { Link } from 'react-router-dom'
import type { LinkProps } from 'react-router-dom'
import { cx } from '@/lib/cx'
import styles from './Button.module.css'
import type { ButtonSize, ButtonVariant } from './Button'

interface ButtonLinkProps extends LinkProps {
  variant?: ButtonVariant
  size?: ButtonSize
}

/** Link de navegação com a aparência de um botão. */
export function ButtonLink({ variant = 'primary', size = 'md', className, ...rest }: ButtonLinkProps) {
  return <Link className={cx(styles.button, styles[variant], styles[size], className)} {...rest} />
}
