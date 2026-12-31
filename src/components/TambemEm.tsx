export interface Destino {
  rotulo: string
  n: number
  ir: () => void
}

/** Onde mais a pesquisa achou vagas: cada botão leva até lá, com o mesmo texto. */
export function TambemEm({ destinos }: { destinos: Destino[] }) {
  const comVagas = destinos.filter((d) => d.n > 0)
  if (!comVagas.length) return null
  return (
    <p className="flex items-center gap-2 flex-wrap text-xs text-slate-500 dark:text-slate-400">
      <span>Também em:</span>
      {comVagas.map((d) => (
        <button
          key={d.rotulo}
          type="button"
          onClick={d.ir}
          className="px-2.5 py-1 rounded-lg font-semibold bg-indigo-50 text-indigo-700 hover:bg-indigo-100 dark:bg-indigo-950/40 dark:text-indigo-300 dark:hover:bg-indigo-950 transition"
        >
          {d.rotulo} ({d.n})
        </button>
      ))}
    </p>
  )
}
