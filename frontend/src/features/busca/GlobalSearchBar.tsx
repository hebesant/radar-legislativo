import { useNavigate } from 'react-router-dom'
import { SearchBar } from '@/components/ui'

interface Props {
  size?: 'md' | 'lg'
  className?: string
  /** Chamado após a navegação (ex.: fechar o menu móvel). */
  onDone?: () => void
}

/** Busca global do site: leva à lista de proposições filtrada pelo termo. */
export function GlobalSearchBar({ size = 'md', className, onDone }: Props) {
  const navigate = useNavigate()
  return (
    <SearchBar
      size={size}
      className={className}
      placeholder={size === 'lg' ? 'Buscar por tema, ementa ou palavra-chave…' : 'Buscar proposições…'}
      onSearch={(q) => {
        navigate(q ? `/proposicoes?q=${encodeURIComponent(q)}` : '/proposicoes')
        onDone?.()
      }}
    />
  )
}
