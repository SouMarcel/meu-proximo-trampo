"""Limpeza automática (spec 066): só o que está fora do funil e é antigo; apaga anotação e documentos; só liga
com confirmação."""
import http.client
import io
import json
import sys
import threading
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_limpeza import DIA, Base, antes, banco, crit, filtros, gravar, vaga

import agendamento  # noqa: E402
import agendador  # noqa: E402
import vagas  # noqa: E402


class TestAutomatica(Base):
    def setUp(self):
        super().setUp()
        gravar(vaga("pend", encontrada_em=antes(15), aderencia=None, anotacao="ligar depois",
                    documentos=[{"tipo": "carta", "nome": "c1"}]),
               vaga("novo", encontrada_em=antes(14)),
               vaga("fora", triagem="fora", encontrada_em=antes(40), triada_em=antes(1)),
               vaga("mao", origem="manual", encontrada_em=antes(40)),
               vaga("salva", triagem="seguir", etapa="salva", encontrada_em=antes(90), anotacao="fica",
                    documentos=[{"tipo": "carta", "nome": "c2"}]),
               vaga("enc", triagem="seguir", etapa="encerrada", encontrada_em=antes(90)))
        for nome, vid in (("c1", "pend"), ("c2", "salva")):
            meta = {"nome": nome, "tipo": "carta", "alvo": {"tipo": "vaga", "id": vid}}
            (self.pasta_curriculos / f"{nome}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
            (self.pasta_curriculos / f"{nome}.txt").write_text("texto", encoding="utf-8")

    def test_previa(self):
        v0 = banco.versao()
        self.assertEqual(banco.prever_limpeza_automatica(15, DIA),
                         {"total": 3, "com_documentos": 1, "com_anotacao": 1})
        self.assertEqual(banco.versao(), v0)

    def test_remove_so_fora_do_funil_e_apaga_anotacao_e_documentos(self):
        r = banco.limpar(automatica_dias=15, dia=DIA)
        self.assertEqual((r["arquivadas"], r["encerradas"]), (3, 0))
        for vid in ("pend", "fora", "mao"):
            self.assertTrue(banco.arquivada(banco.obter(vid)), vid)
        for vid in ("novo", "salva", "enc"):
            self.assertFalse(banco.arquivada(banco.obter(vid)), vid)
        self.assertNotIn("anotacao", banco.obter("pend"))
        self.assertFalse((self.pasta_curriculos / "c1.txt").exists())
        self.assertEqual(banco.obter("salva")["anotacao"], "fica")
        self.assertTrue((self.pasta_curriculos / "c2.txt").exists())

    def test_limpeza_manual_continua_guardando_a_anotacao(self):
        banco.limpar(["pend"], crit=crit(), dia=DIA)
        self.assertEqual(banco.obter("pend").get("anotacao"), "ligar depois")


class TestRelogioLimpeza(Base):
    def setUp(self):
        super().setUp()
        self.cache = self.tmp / ".cache"
        self.config = {"limpeza_automatica": {"ligada": True, "dias": 15}}
        filtros.CONFIG.write_text(json.dumps(self.config), encoding="utf-8")
        for p in (mock.patch.object(vagas, "CACHE", self.cache),
                  mock.patch.object(agendamento, "CACHE", self.cache),
                  mock.patch.object(agendamento, "ARQ_ESTADO", self.cache / "agendamento.json"),
                  mock.patch.object(agendamento, "ARQ_RETOMADAS", self.cache / "retomadas.json")):
            p.start()
            self.addCleanup(p.stop)
        self.ag = agendador.Agendador()
        livre = mock.patch.object(agendador.Agendador, "ocupado", return_value=False)
        livre.start()
        self.addCleanup(livre.stop)

    def test_data_ausente_quebrada_e_sete_dias(self):
        agora = datetime(2026, 6, 30, 10)
        self.assertTrue(agendamento.limpeza_devida({}, agora))
        self.assertTrue(agendamento.limpeza_devida({"limpeza": {"em": "quebrada"}}, agora))
        self.assertFalse(agendamento.limpeza_devida({"limpeza": {"em": agora.isoformat()}}, agora))
        self.assertFalse(agendamento.limpeza_devida(
            {"limpeza": {"em": (agora - timedelta(days=7) + timedelta(seconds=1)).isoformat()}}, agora))
        self.assertTrue(agendamento.limpeza_devida(
            {"limpeza": {"em": (agora - timedelta(days=7)).isoformat()}}, agora))

    def test_tick_limpa_uma_vez_e_novamente_apos_sete_dias(self):
        dia = banco.hoje()
        gravar(vaga("antiga", encontrada_em=antes(20, dia)), vaga("nova", encontrada_em=antes(2, dia)),
               vaga("aplicada", etapa="aplicada", encontrada_em=antes(40, dia)))
        agora = datetime.fromisoformat(f"{dia}T10:00:00")
        with mock.patch.object(banco, "limpar", wraps=banco.limpar) as limpar:
            self.ag.tick(agora)
            self.assertTrue(banco.arquivada(banco.obter("antiga")))
            self.assertFalse(banco.arquivada(banco.obter("nova")))
            self.assertFalse(banco.arquivada(banco.obter("aplicada")))
            self.assertEqual(agendamento.ler_estado()["limpeza"]["removidas"], 1)
            self.ag.tick(agora + timedelta(minutes=1))
            limpar.assert_called_once_with(automatica_dias=15)
            self.ag.tick(agora + timedelta(days=7))
            self.assertEqual(limpar.call_count, 2)

    def test_tick_nao_limpa_quando_desligada_ou_ocupado(self):
        dia = banco.hoje()
        gravar(vaga("antiga", encontrada_em=antes(20, dia)))
        agora = datetime.fromisoformat(f"{dia}T10:00:00")
        filtros.salvar_limpeza_automatica({"ligada": False})
        with mock.patch.object(banco, "limpar", wraps=banco.limpar) as limpar:
            self.ag.tick(agora)
            limpar.assert_not_called()
            filtros.salvar_limpeza_automatica({"ligada": True})
            with mock.patch.object(agendador.Agendador, "ocupado", return_value=True):
                self.ag.tick(agora)
            limpar.assert_not_called()
        self.assertNotIn("limpeza", agendamento.ler_estado())


class TestComando(Base):
    def setUp(self):
        super().setUp()
        self.cache = self.tmp / ".cache"
        for p in (mock.patch.object(vagas, "CACHE", self.cache),
                  mock.patch.object(agendamento, "CACHE", self.cache),
                  mock.patch.object(agendamento, "ARQ_ESTADO", self.cache / "agendamento.json"),
                  mock.patch.object(agendamento, "ARQ_RETOMADAS", self.cache / "retomadas.json")):
            p.start()
            self.addCleanup(p.stop)

    def executar(self, *args):
        with mock.patch.object(sys, "argv", ["vagas.py", "agendamento", *args]), \
             mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            codigo = vagas.main()
        return codigo, out.getvalue()

    def test_ligar_sem_confirmar_mostra_previa_e_nao_grava(self):
        gravar(vaga("antiga", encontrada_em=antes(20), anotacao="nota"))
        codigo, texto = self.executar("--completar", "sim", "--limpeza-automatica", "sim")
        self.assertEqual(codigo, 1)
        self.assertFalse(filtros.CONFIG.exists())
        self.assertIn("Prévia: 1 vagas, 0 com documentos, 1 com anotação.", texto)
        self.assertIn("Use --confirmar para gravar.", texto)

    def test_confirmar_grava_opcoes_e_mostra_estado_da_limpeza(self):
        codigo, texto = self.executar("--continuar", "sim", "--completar", "sim",
                                      "--limpeza-automatica", "sim", "--dias", "30", "--confirmar")
        self.assertEqual(codigo, 0)
        cfg = json.loads(filtros.CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(cfg["agendamento"]["continuar"], True)
        self.assertEqual(cfg["agendamento"]["completar"], True)
        self.assertEqual(cfg["limpeza_automatica"], {"ligada": True, "dias": 30})
        self.assertIn("Completar descrições: sim", texto)
        self.assertIn("Limpeza automática: ligada (30 dias)", texto)
        self.assertIn("Última limpeza automática: nenhuma", texto)


class TestRota(Base):
    def setUp(self):
        super().setUp()
        import servidor
        p = mock.patch.object(servidor.Handler, "hosts_permitidos", {"127.0.0.1"})
        p.start()
        self.addCleanup(p.stop)
        self.srv = servidor.ThreadingHTTPServer(("127.0.0.1", 0), servidor.Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def put(self, caminho, corpo):
        porta = self.srv.server_address[1]
        c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
        c.request("PUT", caminho, json.dumps(corpo), {"Content-Type": "application/json"})
        r = c.getresponse()
        return r.status, json.loads(r.read())

    def ligada(self):
        return filtros.efetivos(filtros.ler_config())["limpeza_automatica"]["ligada"]

    def test_ligar_exige_confirmar_e_salvar_a_manual_nao_mexe(self):
        st, r = self.put("/api/limpeza/automatica", {"ligada": True})
        self.assertEqual(st, 409)
        self.assertIn("total", r["previa"])
        self.assertFalse(self.ligada())
        st, r = self.put("/api/limpeza/automatica", {"ligada": True, "confirmar": True})
        self.assertEqual((st, r["automatica"]), (200, {"ligada": True, "dias": 15}))
        self.assertEqual(self.put("/api/limpeza/automatica", {"dias": 7})[0], 409)
        self.assertEqual(self.put("/api/limpeza", {"criterios": filtros.limpeza_padrao()})[0], 200)
        self.assertTrue(self.ligada())
        self.assertEqual(self.put("/api/limpeza/automatica", {"ligada": False})[0], 200)


if __name__ == "__main__":
    unittest.main()
