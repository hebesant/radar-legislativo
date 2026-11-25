import { Route, Routes } from 'react-router-dom'
import { MainLayout } from '@/components/layout'
import { HomePage } from '@/features/home'
import { ParlamentarDetalhePage, ParlamentaresPage } from '@/features/parlamentares'
import { PartidoDetalhePage, PartidosPage } from '@/features/partidos'
import { ProposicaoDetalhePage, ProposicoesPage } from '@/features/proposicoes'
import { VotacaoDetalhePage, VotacoesPage } from '@/features/votacoes'
import { NotFoundPage } from './NotFoundPage'

/** Mapa de rotas do site. Novas páginas: crie a feature e registre aqui. */
export function AppRoutes() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route index element={<HomePage />} />
        <Route path="proposicoes" element={<ProposicoesPage />} />
        <Route path="proposicoes/:id" element={<ProposicaoDetalhePage />} />
        <Route path="parlamentares" element={<ParlamentaresPage />} />
        <Route path="parlamentares/:id" element={<ParlamentarDetalhePage />} />
        <Route path="partidos" element={<PartidosPage />} />
        <Route path="partidos/:id" element={<PartidoDetalhePage />} />
        <Route path="votacoes" element={<VotacoesPage />} />
        <Route path="votacoes/:id" element={<VotacaoDetalhePage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
