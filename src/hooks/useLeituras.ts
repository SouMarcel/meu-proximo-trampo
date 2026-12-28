import { useEffect, useState } from "react"
import * as agendamentoApi from "../services/api/agendamento"
import type { EstadoAgendamento } from "../types/api"
import { diaMes, horaDe, hoje } from "../utils/formatters"

function fraseDeProxima(iso: string): string | null {
  const data = new Date(iso)
  if (Number.isNaN(data.getTime()) || data.getTime() <= Date.now()) return null

  const hora = horaDe(iso)
  if (!hora) return null
  return iso.slice(0, 10) === hoje()
    ? `O sistema volta a tentar a partir das ${hora}.`
    : `O sistema volta a tentar a partir de ${diaMes(iso)} às ${hora}.`
}

export function quandoVoltaALer(estado: EstadoAgendamento | null): string | null {
  if (!estado || !estado.agendamento.completar || estado.leituras.pendentes === 0) return null

  if (estado.leituras.proxima) {
    const proxima = fraseDeProxima(estado.leituras.proxima)
    if (proxima) return proxima
  }

  const espera = estado.leituras.espera[0]
  if (espera?.ate) {
    const retorno = fraseDeProxima(espera.ate)
    if (retorno) return retorno
  }

  return "O sistema volta a tentar em poucos minutos."
}

export function useLeituras(gatilho?: unknown): EstadoAgendamento | null {
  const [estado, setEstado] = useState<EstadoAgendamento | null>(null)

  useEffect(() => {
    let vivo = true

    const carregar = async () => {
      try {
        const atual = await agendamentoApi.ler()
        if (vivo) setEstado(atual)
      } catch {
        // mantém o último estado conhecido
      }
    }

    void carregar()
    const intervalo = window.setInterval(carregar, 60000)

    return () => {
      vivo = false
      window.clearInterval(intervalo)
    }
  }, [gatilho])

  return estado
}
