"""Relógio da busca agendada (spec 064): a cada 30 segundos vê se a busca do dia deve rodar.

As regras (horário, tolerância, busca manual recente) ficam em agendamento.py; aqui só o laço, a espera
quando há outra busca ou leitura em andamento e o registro do que aconteceu no estado do agendamento.
"""
from __future__ import annotations

import sys
import threading
from datetime import datetime, timedelta

import banco
import buscador
import analise

RAIZ = banco.DASH.parent
INTERVALO = 30  # segundos entre uma olhada e outra


def _raiz():
    if str(RAIZ) not in sys.path:
        sys.path.insert(0, str(RAIZ))


def _agendamento():
    _raiz()
    import agendamento
    return agendamento


def _vagas():
    _raiz()
    import vagas
    return vagas


def _filtros():
    _raiz()
    import filtros
    return filtros


class Agendador:
    def __init__(self):
        self._parar = threading.Event()
        self._thread: threading.Thread | None = None
        self._devida: str | None = None  # slot ISO da busca que já deve rodar e espera ficar livre

    def iniciar(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._parar.clear()
        self._thread = threading.Thread(target=self._laco, daemon=True, name="agendador")
        self._thread.start()

    def parar(self) -> None:
        self._parar.set()

    def _laco(self) -> None:
        while not self._parar.is_set():
            try:
                self.tick(datetime.now())
            except Exception as e:  # o relógio nunca cai por um erro de uma olhada
                print(f"[agendador] erro: {e!r}", file=sys.stderr)
            self._parar.wait(INTERVALO)

    @staticmethod
    def ocupado() -> bool:
        v = _vagas()
        return (buscador.BUSCA.rodando() or v.ocupada() is not None or buscador.COMPLETAR.rodando()
                or v._LEITURA.locked())

    def estado(self, agora: datetime | None = None) -> dict:
        b_est = buscador.BUSCA.estado()
        origem = b_est.get("origem") if isinstance(b_est, dict) else None
        esta_rodando = buscador.BUSCA.rodando() or (b_est.get("situacao") not in ("concluida", "cancelada", "falha", "ociosa", "externa", "interrompida") if isinstance(b_est, dict) else False)
        rodando = b_est if (origem == "agendada" and esta_rodando) else None
        pagina = _agendamento().estado_para_pagina(agora, devida=self._devida is not None, rodando=rodando)
        return {**pagina, **self._estado_066(agora or datetime.now())}

    def _estado_066(self, agora: datetime) -> dict:
        """Leituras automáticas e limpeza automática para a página (spec 066)."""
        v, fm = _vagas(), _filtros()
        cfg = fm.efetivos(fm.ler_config())
        estado = _agendamento().ler_estado()
        leituras = estado.get("leituras") if isinstance(estado.get("leituras"), dict) else {}
        nomes = [n for n in cfg.get("fontes", []) if hasattr(v.FONTES.get(n), "descrever")
                 and not getattr(v.FONTES[n], "COM_LOGIN", False)]
        plataformas = {v.FONTES[n].PLATAFORMA for n in nomes}
        pendentes = sum(1 for x in banco.listar_vagas()
                        if x.get("plataforma") in plataformas and not banco.arquivada(x) and not x.get("etapa")
                        and x.get("triagem") == "pendente" and not str(x.get("descricao") or "").strip()
                        and banco.entra_na_fila(x))
        hoje = leituras.get("dia") == agora.date().isoformat()
        esperas = v.fontes_em_espera(nomes, pagina=False)
        ate = {e["nome"]: e["ate"] for e in esperas}  # portal em espera: nada é lido antes do fim dela
        horas = sorted(max(h, ate.get(n, h)) for n, h in (leituras.get("proxima") or {}).items() if isinstance(h, str))
        fins = [str(i["fim"]) for i in v.ler_historico() if i.get("fim")]
        if horas and fins:  # o horário sorteado antes da busca não vale durante as 2 h de espera
            liberada = datetime.fromisoformat(max(fins)) + timedelta(hours=2)
            horas[0] = max(horas[0], liberada.isoformat(timespec="seconds"))
        limpeza = cfg["limpeza_automatica"]
        ultima = estado.get("limpeza") if isinstance(estado.get("limpeza"), dict) else None
        proxima = None
        if limpeza["ligada"]:
            try:
                proxima = (datetime.fromisoformat(ultima["em"]) + timedelta(days=7)).isoformat(timespec="seconds")
            except (TypeError, KeyError, ValueError):
                proxima = agora.isoformat(timespec="seconds")
        return {"completar": cfg["agendamento"]["completar"],
                "leituras": {"pendentes": pendentes, "ultima": leituras.get("ultima"),
                             "proxima": horas[0] if horas and pendentes else None,
                             "lidas_hoje": sum((leituras.get("lidas") or {}).values()) if hoje else 0,
                             "espera": [{k: e[k] for k in ("portal", "ate", "motivo")}
                                        for e in esperas]},
                "limpeza_automatica": {**limpeza, "ultima": ultima, "proxima": proxima}}

    def tick(self, agora: datetime) -> None:
        ag = _agendamento()
        fm = _filtros()
        efetivos = fm.efetivos(fm.ler_config())
        config = efetivos["agendamento"]
        estado = ag.ler_estado()
        armado = estado.get("armado") if isinstance(estado.get("armado"), dict) else None
        if not config.get("ligado"):
            if "armado" in estado:
                estado.pop("armado", None)
                ag.gravar_estado(estado)
            self._devida = None
        elif not armado or armado.get("horario") != config.get("horario"):
            estado["armado"] = {
                "horario": config.get("horario", "08:00"),
                "desde": agora.isoformat(timespec="seconds"),
            }
            ag.gravar_estado(estado)
            self._devida = None
        limpeza = efetivos["limpeza_automatica"]
        if limpeza["ligada"] and ag.limpeza_devida(estado, agora) and not self.ocupado():
            estado["limpeza"] = {"em": agora.isoformat(timespec="seconds"),
                                 "removidas": 0, "nao_removidas": 0}
            ag.gravar_estado(estado)
            resultado = banco.limpar(automatica_dias=limpeza["dias"])
            estado["limpeza"]["removidas"] = resultado["arquivadas"]
            estado["limpeza"]["nao_removidas"] = len(resultado["nao_arquivadas"])
            ag.gravar_estado(estado)
        slot = ag.horario_devido(config, agora).strftime("%Y-%m-%dT%H:%M")
        iniciou = False
        if self._devida is not None and self._devida != slot:
            self._devida = None
        situacao, motivo = ag.decidir_agendada(config, agora, estado, _vagas().ler_historico())
        if situacao == "pulada":
            self._devida = None
            ag.registrar_evento(estado, {"tipo": "agendada", "situacao": situacao,
                                         "em": agora.isoformat(timespec="seconds"), "motivo": motivo}, slot=slot)
            ag.gravar_estado(estado)
        elif situacao == "rodar":
            self._devida = slot
            iniciou = self._tentar(agora, estado, slot)
        elif self._devida == slot:
            self._devida = None
        self._retomadas(agora, config, estado, livre=self._devida is None and not iniciou)
        if config["completar"]:
            v = _vagas()
            if not self.ocupado() and ag.leitura_liberada(v.ler_historico(), agora):
                leituras = estado.get("leituras")
                if not isinstance(leituras, dict):
                    leituras = {}
                proxima = leituras.get("proxima")
                if not isinstance(proxima, dict):
                    proxima = {}
                lidas = leituras.get("lidas")
                if not isinstance(lidas, dict):
                    lidas = {}
                dia = agora.date().isoformat()
                if leituras.get("dia") != dia:
                    lidas = {}
                leituras["dia"] = dia
                leituras["lidas"] = lidas
                leituras.setdefault("ultima", None)

                historico = v.ler_historico()
                ultima_busca = None
                for item in historico:
                    if not isinstance(item, dict) or not item.get("fim"):
                        continue
                    try:
                        fim = datetime.fromisoformat(str(item["fim"]))
                    except (TypeError, ValueError):
                        continue
                    if (fim.tzinfo is None) != (agora.tzinfo is None):
                        fim = fim.replace(tzinfo=agora.tzinfo)
                    if ultima_busca is None or fim > ultima_busca:
                        ultima_busca = fim

                leituras["proxima"] = proxima
                estado["leituras"] = leituras
                ag.gravar_estado(estado)

                for nome in efetivos.get("fontes", []):
                    fonte = v.FONTES.get(nome)
                    if (fonte is None or not hasattr(fonte, "descrever")
                            or getattr(fonte, "COM_LOGIN", False)
                            or v.fontes_em_espera([nome], pagina=False)):
                        continue
                    fila = banco.fila_leitura(fonte.PLATAFORMA, agora)
                    if not fila:
                        continue
                    pausa_portal = fonte.pausa()["faixa"][0] if hasattr(fonte, "pausa") else 0

                    prevista = None
                    if isinstance(proxima.get(nome), str):
                        try:
                            prevista = datetime.fromisoformat(proxima[nome])
                        except ValueError:
                            pass
                    if prevista is not None and (prevista.tzinfo is None) != (agora.tzinfo is None):
                        prevista = prevista.replace(tzinfo=agora.tzinfo)
                    if prevista is None or (ultima_busca is not None and prevista < ultima_busca):
                        proxima[nome] = ag.proxima_leitura(agora, pausa_portal).isoformat(timespec="seconds")
                        ag.gravar_estado(estado)
                        continue
                    if prevista > agora:
                        continue

                    proxima[nome] = ag.proxima_leitura(agora, pausa_portal).isoformat(timespec="seconds")
                    ag.gravar_estado(estado)
                    resultado = v.ler_automatica(nome, fila[0], agora)
                    if resultado == "lida":
                        lidas[nome] = int(lidas.get(nome) or 0) + 1
                        leituras["ultima"] = agora.isoformat(timespec="seconds")
                        estado["analise_pedida"] = agora.isoformat(timespec="seconds")
                        ag.gravar_estado(estado)
                        analise.FILA.pedir()
                    elif resultado == "bloqueio" and not v.fontes_em_espera([nome], pagina=False):
                        proxima[nome] = (agora + timedelta(hours=6)).isoformat(timespec="seconds")
                        ag.gravar_estado(estado)

            vagas_pendentes = banco.listar_vagas()
            if any(not banco.arquivada(vaga) and not vaga.get("etapa")
                   and vaga.get("triagem") == "pendente" and analise.precisa(vaga)
                   for vaga in vagas_pendentes):
                ultima_pedida = None
                if isinstance(estado.get("analise_pedida"), str):
                    try:
                        ultima_pedida = datetime.fromisoformat(estado["analise_pedida"])
                    except ValueError:
                        pass
                if ultima_pedida is not None and (ultima_pedida.tzinfo is None) != (agora.tzinfo is None):
                    ultima_pedida = ultima_pedida.replace(tzinfo=agora.tzinfo)
                if ultima_pedida is None or agora - ultima_pedida >= timedelta(minutes=30):
                    estado["analise_pedida"] = agora.isoformat(timespec="seconds")
                    ag.gravar_estado(estado)
                    analise.FILA.pedir()

    def _retomadas(self, agora: datetime, config: dict, estado: dict, livre: bool) -> None:
        ag = _agendamento()
        v = _vagas()
        retomadas = ag.ler_retomadas()
        devidas, atualizadas, eventos = ag.retomadas_devidas(
            retomadas, agora, config, em_espera=lambda n: bool(v.fontes_em_espera([n], pagina=False)))
        nome = devidas[0] if devidas and livre and not self.ocupado() else None
        if nome:
            # adia já: se a busca não rodar o portal, a retomada não reinicia a cada olhada
            atualizadas[nome]["proxima"] = (agora + ag.INTERVALO_RETOMADA).isoformat(timespec="minutes")
        if atualizadas != retomadas:
            ag.gravar_retomadas(atualizadas)  # antes de iniciar: a busca grava o resultado dela por cima
        for e in eventos:
            ag.registrar_evento(estado, e)
        if nome:
            evento = {"tipo": "retomada", "portal": atualizadas[nome].get("portal", nome),
                      "em": agora.isoformat(timespec="seconds")}
            try:
                buscador.BUSCA.iniciar(origem="retomada", retomada=nome)
                evento["situacao"] = "rodou"
            except (buscador.BuscaRecusada, ValueError) as e:
                evento.update(situacao="falha", motivo=str(e))
            ag.registrar_evento(estado, evento)
            eventos.append(evento)
        if eventos:
            ag.gravar_estado(estado)

    def _tentar(self, agora: datetime, estado: dict, slot: str) -> bool:
        if self.ocupado():
            return False  # tenta de novo na próxima olhada, mesmo depois da tolerância
        ag = _agendamento()
        evento = {"tipo": "agendada", "em": agora.isoformat(timespec="seconds")}
        horario_slot = datetime.fromisoformat(slot)
        if horario_slot.tzinfo is not None and agora.tzinfo is None:
            horario_slot = horario_slot.replace(tzinfo=None)
        elif agora.tzinfo is not None and horario_slot.tzinfo is None:
            horario_slot = horario_slot.replace(tzinfo=agora.tzinfo)
        try:
            buscador.BUSCA.iniciar(origem="agendada")
            evento["situacao"] = "rodou"
            if agora > horario_slot + ag.TOLERANCIA:
                evento["atrasada"] = True
        except (buscador.BuscaRecusada, ValueError) as e:
            evento.update(situacao="falha", motivo=str(e))
        self._devida = None
        ag.registrar_evento(estado, evento, slot=slot)
        ag.gravar_estado(estado)
        return True


AGENDADOR = Agendador()
