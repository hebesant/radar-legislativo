import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import Inicio from './pages/Inicio'
import NaoEncontrado from './pages/NaoEncontrado'
import ParlamentarDetalhe from './pages/ParlamentarDetalhe'
import Parlamentares from './pages/Parlamentares'
import ProposicaoDetalhe from './pages/ProposicaoDetalhe'
import Proposicoes from './pages/Proposicoes'
import VotacaoDetalhe from './pages/VotacaoDetalhe'
import Votacoes from './pages/Votacoes'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Inicio />} />
          <Route path="proposicoes" element={<Proposicoes />} />
          <Route path="proposicoes/:id" element={<ProposicaoDetalhe />} />
          <Route path="parlamentares" element={<Parlamentares />} />
          <Route path="parlamentares/:id" element={<ParlamentarDetalhe />} />
          <Route path="votacoes" element={<Votacoes />} />
          <Route path="votacoes/:id" element={<VotacaoDetalhe />} />
          <Route path="*" element={<NaoEncontrado />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
