import type { Vaga } from "../types/api"
import { paisDe } from "./formatters"

/** O texto da caixa de pesquisa, comum às três telas de vagas. */
export function bateBusca(v: Vaga, texto: string, internacional = false): boolean {
  const q = texto.trim().toLowerCase()
  if (!q) return true
  const campos = [v.titulo, v.empresa, v.descricao, ...(v.termos || [])]
  // na Internacional, também o local e o país (spec 044)
  if (internacional) campos.push(v.local, paisDe(v))
  return campos.some((c) => (c || "").toLowerCase().includes(q))
}
