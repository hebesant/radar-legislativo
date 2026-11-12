import { ButtonLink, PageHeader } from '@/components/ui'

export function NotFoundPage() {
  return (
    <>
      <PageHeader titulo="Página não encontrada" descricao="O endereço acessado não existe ou foi movido." />
      <ButtonLink to="/">Voltar ao início</ButtonLink>
    </>
  )
}
