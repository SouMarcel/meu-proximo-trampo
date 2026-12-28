/**
 * Aba Agendamento dos filtros da busca (spec 064): busca diária e retomada do que faltou.
 * Tem fluxo próprio (GET/PUT /api/agendamento) e não entra no Salvar filtros.
 */
import { useEffect, useState } from "react"
import { Loader2 } from "lucide-react"
import * as agendamentoApi from "../../services/api/agendamento"
import { ehErroApi, mensagemDeErro } from "../../services/api"
import { AvisoSoLeitura } from "../../contexto/Ferramenta"
import type { Agendamento, LeiturasAgendamento, LimpezaAutomatica, PreviaLimpezaAutomatica } from "../../types/api"
import { diaMes, horaDe, hoje } from "../../utils/formatters"

const SEC = "space-y-2 pb-4 border-b border-slate-100 dark:border-slate-800 last:border-0"
const H = "font-bold text-sm text-slate-900 dark:text-white"
const DICA = "text-[11px] text-slate-500 dark:text-slate-400"
const CAMPO =
  "px-3 py-2 rounded-xl text-xs sm:text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20 disabled:opacity-60"
const ROTULO = "text-xs font-semibold text-slate-600 dark:text-slate-300 block mb-1"
const AVISO_AMBAR =
  "p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900 text-amber-900 dark:text-amber-200 text-xs"
const BOTAO =
  "px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-60 disabled:cursor-not-allowed transition"

function formatarIso(iso: string | null | undefined) {
  if (!iso) return "Ainda não"
  const data = new Date(iso)
  return Number.isNaN(data.getTime())
    ? iso
    : data.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })
}

export default function AgendamentoAba({ podeSalvar }: { podeSalvar: boolean }) {
  const [valor, setValor] = useState<Agendamento | null>(null)
  const [leituras, setLeituras] = useState<LeiturasAgendamento | null>(null)
  const [limpeza, setLimpeza] = useState<LimpezaAutomatica | null>(null)
  const [avisoLogin, setAvisoLogin] = useState<string | null>(null)
  const [podeAlterar, setPodeAlterar] = useState(true)
  const [salvando, setSalvando] = useState(false)
  const [salvo, setSalvo] = useState(false)
  const [erro, setErro] = useState("")
  const [salvandoLimpeza, setSalvandoLimpeza] = useState(false)
  const [erroLimpeza, setErroLimpeza] = useState("")
  const [previaLimpeza, setPreviaLimpeza] = useState<PreviaLimpezaAutomatica | null>(null)
  const [confirmacaoLimpeza, setConfirmacaoLimpeza] = useState<{
    ligada: boolean
    dias: number
  } | null>(null)
  const [diasAntesConfirmacao, setDiasAntesConfirmacao] = useState<number | null>(null)

  useEffect(() => {
    let vivo = true
    agendamentoApi
      .ler()
      .then((r) => {
        if (!vivo) return
        setValor(r.agendamento)
        setLeituras(r.leituras)
        setLimpeza(r.limpeza_automatica)
        setAvisoLogin(r.aviso_login)
        setPodeAlterar(r.pode_alterar)
        setDiasAntesConfirmacao(null)
      })
      .catch((e) => vivo && setErro(mensagemDeErro(e, "Não foi possível ler o agendamento.")))
    return () => {
      vivo = false
    }
  }, [])

  if (!valor) {
    return erro ? (
      <p role="alert" className="text-xs text-rose-600 dark:text-rose-400">
        {erro}
      </p>
    ) : (
      <p className={`${DICA} flex items-center gap-2`}>
        <Loader2 className="w-3.5 h-3.5 animate-spin" /> Carregando…
      </p>
    )
  }

  const mudar = (parte: Partial<Agendamento>) => {
    setValor({ ...valor, ...parte })
    setSalvo(false)
  }

  const salvar = async () => {
    setSalvando(true)
    setErro("")
    setSalvo(false)
    try {
      const r = await agendamentoApi.gravar(valor)
      setValor(r.agendamento)
      setLeituras(r.leituras)
      setLimpeza(r.limpeza_automatica)
      setAvisoLogin(r.aviso_login)
      setPodeAlterar(r.pode_alterar)
      setSalvo(true)
    } catch (e) {
      setErro(mensagemDeErro(e, "Não foi possível salvar o agendamento."))
    } finally {
      setSalvando(false)
    }
  }

  const aplicarLimpeza = async (dados: { ligada: boolean; dias: number }, confirmar = false) => {
    setSalvandoLimpeza(true)
    setErroLimpeza("")
    setPreviaLimpeza(null)
    setConfirmacaoLimpeza(null)
    try {
      await agendamentoApi.gravarLimpezaAutomatica(confirmar ? { ...dados, confirmar: true } : dados)
      // o PUT devolve o estado da aba Limpeza: o desta aba é relido
      setLimpeza((await agendamentoApi.ler()).limpeza_automatica)
      setDiasAntesConfirmacao(null)
    } catch (e) {
      if (ehErroApi(e) && e.status === 409 && e.dados?.previa) {
        setPreviaLimpeza(e.dados.previa)
        setConfirmacaoLimpeza(dados)
      } else {
        setErroLimpeza(mensagemDeErro(e, "Não foi possível alterar a limpeza automática."))
      }
    } finally {
      setSalvandoLimpeza(false)
    }
  }

  const mudarLigadaLimpeza = (ligada: boolean) => {
    if (!limpeza) return
    void aplicarLimpeza({ ligada, dias: limpeza.dias })
  }

  const salvarDiasLimpeza = () => {
    if (!limpeza) return
    void aplicarLimpeza({ ligada: limpeza.ligada, dias: limpeza.dias })
  }

  const livre = podeSalvar && podeAlterar && !salvando

  return (
    <>
    <section className={SEC}>
      <h4 className={H}>Busca agendada</h4>
      {!podeSalvar && <AvisoSoLeitura />}
      <label className="flex items-center gap-2 text-xs sm:text-sm text-slate-700 dark:text-slate-200">
        <input
          type="checkbox"
          checked={valor.ligado}
          disabled={!livre}
          onChange={(e) => mudar({ ligado: e.target.checked })}
          className="w-4 h-4 accent-indigo-600"
        />
        <b>Buscar todo dia</b>
      </label>
      <div>
        <label htmlFor="agendamento-horario" className={ROTULO}>
          Horário
        </label>
        <input
          id="agendamento-horario"
          type="time"
          value={valor.horario}
          disabled={!livre}
          onChange={(e) => mudar({ horario: e.target.value })}
          className={CAMPO}
        />
      </div>
      <label className="flex items-start gap-2 text-xs sm:text-sm text-slate-700 dark:text-slate-200">
        <input
          type="checkbox"
          checked={valor.continuar}
          disabled={!livre}
          onChange={(e) => mudar({ continuar: e.target.checked })}
          className="w-4 h-4 mt-0.5 accent-indigo-600"
        />
        <span>
          <b>Continuar de onde parou</b>
          <span className={`block ${DICA}`}>
            Se um portal bloquear, a ferramenta tenta de novo o que faltou a cada 6 horas, até terminar ou até a próxima
            busca agendada.
          </span>
        </span>
      </label>
      <label className="flex items-start gap-2 text-xs sm:text-sm text-slate-700 dark:text-slate-200">
        <input
          type="checkbox"
          checked={valor.completar}
          disabled={!livre}
          onChange={(e) => mudar({ completar: e.target.checked })}
          className="w-4 h-4 mt-0.5 accent-indigo-600"
        />
        <span>
          <b>Completar o que falta durante o dia</b>
          <span className={`block ${DICA}`}>
            2 horas depois da busca, lê uma descrição por vez em cada portal, a cada 1 a 5 minutos, e manda para a nota.
          </span>
        </span>
      </label>
      {leituras && (
        <p className={DICA}>
          Pendentes: <b>{leituras.pendentes}</b> · Lidas hoje: <b>{leituras.lidas_hoje}</b> · Próxima leitura:{" "}
          <b>{formatarIso(leituras.proxima)}</b> · Portais em espera:{" "}
          <b>
            {leituras.espera.length
              ? leituras.espera
                  .map((item) => {
                    const horario = item.ate.slice(0, 10) === hoje()
                      ? `até ${horaDe(item.ate)}`
                      : `até ${diaMes(item.ate)} às ${horaDe(item.ate)}`
                    return `${item.portal} ${horario} (${item.motivo})`
                  })
                  .join(", ")
              : "nenhum"}
          </b>
        </p>
      )}
      <p className={DICA}>
        Se o dashboard estiver desligado no horário, a busca roda quando ele abrir. Se houve uma busca nas 4 horas
        antes, a agendada é pulada. Portais com login ficam de fora.
      </p>
      {avisoLogin && <p className={AVISO_AMBAR}>{avisoLogin}</p>}
      {erro && (
        <p role="alert" className="text-xs text-rose-600 dark:text-rose-400">
          {erro}
        </p>
      )}
      <div className="flex items-center gap-3">
        <button type="button" onClick={salvar} disabled={!livre} className={BOTAO}>
          {salvando ? "Salvando…" : "Salvar"}
        </button>
        {salvo && (
          <span role="status" className="text-xs text-emerald-700 dark:text-emerald-400">
            Agendamento salvo.
          </span>
        )}
      </div>
    </section>
    <section className={SEC}>
      <h4 className={H}>Limpeza automática</h4>
      {limpeza ? (
        <div className="space-y-3">
          <label className="flex items-center gap-2 text-xs sm:text-sm text-slate-700 dark:text-slate-200">
            <input
              type="checkbox"
              checked={limpeza.ligada}
              disabled={!livre || salvandoLimpeza}
              onChange={(e) => mudarLigadaLimpeza(e.target.checked)}
              className="w-4 h-4 accent-indigo-600"
            />
            <b>Limpeza automática ligada</b>
          </label>
          <div>
            <label htmlFor="limpeza-dias" className={ROTULO}>
              Remover vagas após quantos dias
            </label>
            <div className="flex items-center gap-2">
              <input
                id="limpeza-dias"
                type="number"
                min={1}
                max={365}
                value={limpeza.dias}
                disabled={!livre}
                onChange={(e) => {
                  if (diasAntesConfirmacao === null) setDiasAntesConfirmacao(limpeza.dias)
                  setLimpeza({ ...limpeza, dias: Number(e.target.value) })
                }}
                className={`${CAMPO} w-24`}
              />
              <button
                type="button"
                onClick={salvarDiasLimpeza}
                disabled={!livre || salvandoLimpeza || limpeza.dias < 1 || limpeza.dias > 365}
                className={BOTAO}
              >
                {salvandoLimpeza ? "Salvando…" : "Salvar"}
              </button>
            </div>
          </div>
          <p className={DICA}>
            Última limpeza:{" "}
            <b>
              {limpeza.ultima
                ? `${formatarIso(limpeza.ultima.em)} — ${limpeza.ultima.removidas} removidas, ${limpeza.ultima.nao_removidas} não removidas`
                : "ainda não ocorreu"}
            </b>
            {" "}· Próxima limpeza: <b>{formatarIso(limpeza.proxima)}</b>
          </p>
          <p className={DICA}>
            Vaga no funil de Aplicações nunca é removida.
          </p>
          {erroLimpeza && (
            <p role="alert" className="text-xs text-rose-600 dark:text-rose-400">
              {erroLimpeza}
            </p>
          )}
          {previaLimpeza && confirmacaoLimpeza && (
            <div className={AVISO_AMBAR}>
              <p>
                Prévia: <b>{previaLimpeza.total}</b> vagas seriam removidas;{" "}
                <b>{previaLimpeza.com_documentos}</b> têm documentos e{" "}
                <b>{previaLimpeza.com_anotacao}</b> têm anotação.
              </p>
              <p className="mt-2">
                Descrição, anotação, currículos, cartas e respostas dessas vagas são apagados sem volta, agora e nas próximas semanas.
              </p>
              <div className="flex gap-2 mt-3">
                <button
                  type="button"
                  onClick={() => void aplicarLimpeza(confirmacaoLimpeza, true)}
                  disabled={salvandoLimpeza}
                  className={BOTAO}
                >
                  Confirmar
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPreviaLimpeza(null)
                    setConfirmacaoLimpeza(null)
                    if (limpeza && diasAntesConfirmacao !== null) {
                      setLimpeza({ ...limpeza, dias: diasAntesConfirmacao })
                    }
                    setDiasAntesConfirmacao(null)
                  }}
                  disabled={salvandoLimpeza}
                  className="px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-200"
                >
                  Cancelar
                </button>
              </div>
            </div>
          )}
        </div>
      ) : (
        <p className={DICA}>Carregando a limpeza automática…</p>
      )}
    </section>
    </>
  )
}
