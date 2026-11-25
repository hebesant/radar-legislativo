import { Button } from './Button'
import { SelectField, TextField } from './Field'
import type { Opcao } from './Field'
import styles from './FilterBar.module.css'

export interface CampoFiltro {
  nome: string
  rotulo: string
  tipo?: 'text' | 'number' | 'date' | 'select'
  opcoes?: Opcao[]
}

interface FilterBarProps {
  campos: CampoFiltro[]
  valores: Record<string, string>
  onAplicar: (valores: Record<string, string>) => void
}

/** Barra de filtros declarativa. Os valores vêm da URL (ver hooks/useFiltros). */
export function FilterBar({ campos, valores, onAplicar }: FilterBarProps) {
  return (
    <form
      className={styles.bar}
      key={JSON.stringify(valores)}
      onSubmit={(e) => {
        e.preventDefault()
        const fd = new FormData(e.currentTarget)
        const novos: Record<string, string> = {}
        campos.forEach((c) => (novos[c.nome] = String(fd.get(c.nome) ?? '').trim()))
        onAplicar(novos)
      }}
    >
      {campos.map((c) =>
        c.tipo === 'select' ? (
          <SelectField key={`${c.nome}-${c.opcoes?.length ?? 0}`} name={c.nome} label={c.rotulo} opcoes={c.opcoes ?? []} defaultValue={valores[c.nome]} />
        ) : (
          <TextField key={c.nome} name={c.nome} label={c.rotulo} type={c.tipo ?? 'text'} defaultValue={valores[c.nome]} />
        ),
      )}
      <div className={styles.actions}>
        <Button type="submit">Filtrar</Button>
        <Button variant="secondary" onClick={() => onAplicar({})}>Limpar</Button>
      </div>
    </form>
  )
}
