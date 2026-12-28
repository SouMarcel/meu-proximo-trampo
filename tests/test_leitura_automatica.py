"""Leitura automática das descrições e relógio por portal (spec 066)."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "dash")]
import agendamento  # noqa: E402
import analise  # noqa: E402
import agendador  # noqa: E402
import banco  # noqa: E402
import filtros  # noqa: E402
import vagas  # noqa: E402


class FonteFalsa:
    NOME = "falsa"
    PLATAFORMA = "Falsa"
    COM_LOGIN = False

    def __init__(self, retorno="Descrição da vaga", erro=None, bloqueia=False):
        self.retorno = retorno
        self.erro = erro
        self.bloqueia = bloqueia
        self._espera = None
        self.chamadas = []

    def descrever(self, vaga):
        self.chamadas.append(vaga["id"])
        if self.erro:
            raise self.erro
        return self.retorno

    def parada(self):
        return self.bloqueia

    def espera(self):
        return self._espera

    def pausa(self):
        return {"faixa": (0, 0)}


class TestRelogioLeitura(unittest.TestCase):
    def test_duas_horas_e_fim_de_busca_de_qualquer_origem(self):
        agora = datetime(2026, 12, 1, 12)
        self.assertFalse(agendamento.leitura_liberada(
            [{"origem": "retomada", "fim": (agora - timedelta(hours=1)).isoformat()}], agora))
        self.assertTrue(agendamento.leitura_liberada(
            [{"origem": "terminal", "fim": (agora - timedelta(hours=2)).isoformat()}], agora))
        self.assertTrue(agendamento.leitura_liberada([{"fim": "data inválida"}], agora))

    def test_proxima_leitura_respeita_sorteio_e_pausa(self):
        agora = datetime(2026, 12, 1, 12)
        self.assertEqual(agendamento.proxima_leitura(agora, 45, lambda minimo, maximo: 60),
                         agora + timedelta(seconds=60))
        self.assertEqual(agendamento.proxima_leitura(agora, 90, lambda minimo, maximo: 60),
                         agora + timedelta(seconds=90))


class TestLerAutomatica(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patches = [
            mock.patch.object(vagas, "CACHE", Path(self.tmp.name) / ".cache"),
            mock.patch.object(vagas, "ocupada", return_value=None),
            mock.patch.object(banco, "marcar_fora_do_ar"),
            mock.patch.object(banco, "registrar_falha_leitura"),
            mock.patch.object(banco, "completar_descricao"),
        ]
        for patcher in self.patches:
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)
        self.vaga = {"id": "vaga-1"}
        self.agora = datetime(2026, 12, 1, 12)

    def chamar(self, fonte):
        with mock.patch.dict(vagas.FONTES, {"falsa": fonte}):
            return vagas.ler_automatica("falsa", self.vaga, self.agora)

    def test_descricao_gravada(self):
        fonte = FonteFalsa()
        self.assertEqual(self.chamar(fonte), "lida")
        banco.completar_descricao.assert_called_once_with("vaga-1", "Descrição da vaga", None)
        banco.registrar_falha_leitura.assert_not_called()

    def test_404_e_410_marcam_anuncio_fora_do_ar(self):
        for codigo in (404, 410):
            with self.subTest(codigo=codigo):
                banco.marcar_fora_do_ar.reset_mock()
                fonte = FonteFalsa(erro=vagas._comum.FonteErro("não encontrada", codigo=codigo))
                self.assertEqual(self.chamar(fonte), "fora")
                banco.marcar_fora_do_ar.assert_called_once_with("vaga-1")
        banco.registrar_falha_leitura.assert_not_called()

    def test_outro_erro_registra_tentativa(self):
        fonte = FonteFalsa(erro=RuntimeError("falha de leitura"))
        self.assertEqual(self.chamar(fonte), "falha")
        banco.registrar_falha_leitura.assert_called_once_with("vaga-1", self.agora)

    def test_texto_vazio_registra_tentativa(self):
        self.assertEqual(self.chamar(FonteFalsa(retorno="  ")), "falha")
        banco.registrar_falha_leitura.assert_called_once_with("vaga-1", self.agora)

    def test_bloqueio_apos_pedido_nao_registra_tentativa(self):
        fonte = FonteFalsa(bloqueia=True)
        fonte.bloqueia = False

        def descrever(vaga):
            fonte.chamadas.append(vaga["id"])
            fonte.bloqueia = True
            return ""

        fonte.descrever = descrever
        self.assertEqual(self.chamar(fonte), "bloqueio")
        banco.registrar_falha_leitura.assert_not_called()

    def test_fonte_ja_parada_nao_recebe_pedido(self):
        fonte = FonteFalsa(bloqueia=True)
        self.assertEqual(self.chamar(fonte), "bloqueio")
        self.assertEqual(fonte.chamadas, [])
        banco.registrar_falha_leitura.assert_not_called()

    def test_busca_rodando_nao_faz_pedido(self):
        fonte = FonteFalsa()
        with mock.patch.object(vagas, "ocupada", return_value={"situacao": "rodando"}):
            self.assertEqual(self.chamar(fonte), "ocupado")
        self.assertEqual(fonte.chamadas, [])


class TestTickLeituraAutomatica(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        raiz = Path(self.tmp.name)
        self.config = raiz / "config.json"
        self.config.write_text(json.dumps({
            "fontes": ["falsa"],
            "agendamento": {"ligado": False, "completar": True, "continuar": False},
        }), encoding="utf-8")
        self.arq_estado = raiz / ".cache" / "agendamento.json"
        self.fonte = FonteFalsa()
        self.fila = [{"id": "antiga"}, {"id": "nova"}]
        self.patches = [
            mock.patch.object(filtros, "CONFIG", self.config),
            mock.patch.object(vagas, "CACHE", raiz / ".cache"),
            mock.patch.object(agendamento, "CACHE", raiz / ".cache"),
            mock.patch.object(agendamento, "ARQ_ESTADO", self.arq_estado),
            mock.patch.object(agendamento, "ARQ_RETOMADAS", raiz / ".cache" / "retomadas.json"),
            mock.patch.object(agendador.Agendador, "ocupado", return_value=False),
            mock.patch.object(agendador.Agendador, "_retomadas"),
            mock.patch.object(banco, "fila_leitura", return_value=self.fila),
            mock.patch.object(banco, "listar_vagas", return_value=[]),
            mock.patch.object(banco, "completar_descricao"),
            mock.patch.object(banco, "registrar_falha_leitura"),
            mock.patch.object(analise.FILA, "pedir"),
            mock.patch.object(vagas, "fontes_em_espera", return_value=[]),
            mock.patch.object(vagas, "ler_historico", return_value=[]),
            mock.patch.dict(vagas.FONTES, {"falsa": self.fonte}),
        ]
        for patcher in self.patches:
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)
        self.clock = agendador.Agendador()

    def estado(self):
        return agendamento.ler_estado()

    def test_espera_duas_horas_sorteia_e_le_a_mais_antiga_no_tick_seguinte(self):
        agora = datetime(2026, 12, 1, 12)
        with mock.patch.object(vagas, "ler_historico", return_value=[
                {"origem": "chat", "fim": (agora - timedelta(hours=1)).isoformat()}]):
            self.clock.tick(agora)
        self.assertEqual(self.fonte.chamadas, [])
        banco.fila_leitura.assert_not_called()

        fim_busca = agora
        duas_horas = agora + timedelta(hours=2)
        with mock.patch.object(vagas, "ler_historico", return_value=[
                {"origem": "pagina", "fim": fim_busca.isoformat()}]):
            with mock.patch.object(agendamento, "proxima_leitura",
                                   side_effect=lambda instante, pausa: instante + timedelta(seconds=60)):
                self.clock.tick(duas_horas)
                self.assertEqual(self.fonte.chamadas, [])
                with mock.patch.object(vagas, "ler_historico", return_value=[
                        {"origem": "pagina", "fim": fim_busca.isoformat()}]):
                    self.clock.tick(duas_horas + timedelta(seconds=59))
                self.assertEqual(self.fonte.chamadas, [])
                self.clock.tick(duas_horas + timedelta(seconds=60))
        self.assertEqual(self.fonte.chamadas, ["antiga"])
        self.assertEqual(self.estado()["leituras"]["lidas"], {"falsa": 1})
        analise.FILA.pedir.assert_called_once()

    def test_bloqueio_sem_espera_gravada_aguarda_seis_horas(self):
        agora = datetime(2026, 12, 1, 12)
        fonte = self.fonte
        chamadas = []

        def bloquear(vaga):
            chamadas.append(vaga["id"])
            fonte.bloqueia = True
            return ""

        fonte.descrever = bloquear
        limpar_estado = lambda: setattr(fonte, "bloqueia", False)
        with mock.patch.object(vagas._comum, "AO_ESQUECER", [limpar_estado]):
            with mock.patch.object(agendamento, "proxima_leitura", side_effect=lambda instante, pausa: instante):
                self.clock.tick(agora)
                self.clock.tick(agora)
                self.assertEqual(chamadas, ["antiga"])
                self.assertEqual(self.estado()["leituras"]["lidas"], {})
                self.assertEqual(datetime.fromisoformat(self.estado()["leituras"]["proxima"]["falsa"]),
                                 agora + timedelta(hours=6))
                self.clock.tick(agora + timedelta(hours=5, minutes=59))
                self.assertEqual(chamadas, ["antiga"])
                self.assertTrue(fonte.bloqueia)
                self.clock.tick(agora + timedelta(hours=6))
        self.assertEqual(chamadas, ["antiga", "antiga"])

    def test_espera_gravada_impede_pedidos_ate_ser_encerrada(self):
        agora = datetime(2026, 12, 1, 12)
        chamadas = []

        def bloquear(vaga):
            chamadas.append(vaga["id"])
            self.fonte.bloqueia = True
            self.fonte._espera = {"ate": "2026-12-01T12:10:00", "motivo": "limite"}
            return ""

        self.fonte.descrever = bloquear
        vagas.fontes_em_espera.side_effect = lambda nomes, pagina=False: (
            [{"nome": "falsa"}] if self.fonte.espera() else [])
        limpar_estado = lambda: setattr(self.fonte, "bloqueia", False)
        with mock.patch.object(vagas._comum, "AO_ESQUECER", [limpar_estado]):
            with mock.patch.object(agendamento, "proxima_leitura", side_effect=lambda instante, pausa: instante):
                self.clock.tick(agora)
                self.clock.tick(agora)
                self.clock.tick(agora + timedelta(minutes=5))
                self.assertEqual(chamadas, ["antiga"])
                self.fonte._espera = None
                self.clock.tick(agora + timedelta(minutes=10))
        self.assertEqual(chamadas, ["antiga", "antiga"])

    def test_desligado_ou_busca_rodando_nao_pede_descricao(self):
        agora = datetime(2026, 12, 1, 12)
        with mock.patch.object(filtros, "CONFIG", self.config):
            self.config.write_text(json.dumps({
                "fontes": ["falsa"],
                "agendamento": {"ligado": False, "completar": False, "continuar": False},
            }), encoding="utf-8")
            self.clock.tick(agora)
        self.assertEqual(self.fonte.chamadas, [])

        self.config.write_text(json.dumps({
            "fontes": ["falsa"],
            "agendamento": {"ligado": False, "completar": True, "continuar": False},
        }), encoding="utf-8")
        with mock.patch.object(agendador.Agendador, "ocupado", return_value=True):
            self.clock.tick(agora + timedelta(hours=3))
        self.assertEqual(self.fonte.chamadas, [])

    def test_pede_analise_no_maximo_a_cada_trinta_minutos(self):
        vaga = {"id": "com-nota-pendente", "triagem": "pendente", "analise_status": "pendente"}
        banco.fila_leitura.return_value = []
        with mock.patch.object(banco, "listar_vagas", return_value=[vaga]):
            with mock.patch.object(analise, "precisa", return_value=True):
                agora = datetime(2026, 12, 1, 12)
                self.clock.tick(agora)
                self.clock.tick(agora + timedelta(minutes=29))
                self.assertEqual(analise.FILA.pedir.call_count, 1)
                self.clock.tick(agora + timedelta(minutes=30))
        self.assertEqual(analise.FILA.pedir.call_count, 2)


if __name__ == "__main__":
    unittest.main()
