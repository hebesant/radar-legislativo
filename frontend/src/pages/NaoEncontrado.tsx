import { Link } from 'react-router-dom'

export default function NaoEncontrado() {
  return (
    <div className="estado">
      <h1>Página não encontrada</h1>
      <Link to="/">Voltar ao início</Link>
    </div>
  )
}
