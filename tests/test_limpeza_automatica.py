"""Limpeza automática (spec 066): só o que está fora do funil e é antigo; apaga anotação e documentos; só liga
com confirmação."""
import http.client
import json
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_limpeza import DIA, Base, antes, banco, crit, filtros, gravar, vaga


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
