"""Fila de leitura, tentativas e anúncio fora do ar em dash/banco.py (spec 066).
Vagas fictícias, banco e config numa pasta temporária."""
import shutil
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "dash")]
import banco  # noqa: E402
import filtros  # noqa: E402

AGORA = datetime(2026, 6, 30, 12, 0, 0)
HOJE = date.today().isoformat()


def antes(dias: int, base: str = HOJE) -> str:
    return (date.fromisoformat(base) - timedelta(days=dias)).isoformat()


def vaga(vid: str, **campos) -> dict:
    return {
        "id": vid,
        "origem": "busca",
        "plataforma": "LinkedIn",
        "titulo": f"Analista {vid}",
        "empresa": "Empresa Alfa",
        "url": f"https://exemplo.invalid/vaga/{vid}",
        "triagem": "pendente",
        "descricao": "",
        "descricao_pendente": True,
        "encontrada_em": antes(2),
        "criada_em": f"{antes(2)}T10:00:00",
        **campos,
    }


def gravar(*docs):
    with banco.escrita() as con:
        for d in docs:
            banco._gravar(con, d["id"], d)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for p in (
            mock.patch.object(banco, "ARQUIVO", self.tmp / "banco.db"),
            mock.patch.object(banco, "BACKUPS", self.tmp / "backup"),
            mock.patch.object(filtros, "CONFIG", self.tmp / "config.json"),
        ):
            p.start()
            self.addCleanup(p.stop)


class TestEntraNaFila(Base):
    def test_constante_e_limites(self):
        self.assertEqual(banco.TENTATIVAS_LEITURA, 3)
        self.assertTrue(banco.entra_na_fila(vaga("v0")))
        self.assertTrue(banco.entra_na_fila(vaga("v2", leitura_tentativas=2)))
        self.assertFalse(banco.entra_na_fila(vaga("v3", leitura_tentativas=3)))
        self.assertFalse(banco.entra_na_fila(vaga("v4", fora_do_ar_em="2026-06-30T09:00:00")))

    def test_limpeza_automatica_no_config(self):
        antiga = vaga("antiga", encontrada_em=antes(20))
        recente = vaga("recente", encontrada_em=antes(5))
        # desligada (padrão): a vaga antiga ainda entra
        self.assertTrue(banco.entra_na_fila(antiga))
        # ligada com 15 dias: a vaga fora do funil sai da fila
        filtros.salvar_limpeza_automatica({"ligada": True, "dias": 15})
        self.assertFalse(banco.entra_na_fila(antiga))
        self.assertTrue(banco.entra_na_fila(recente))


class TestPendentesDeDescricao(Base):
    def test_exige_entra_na_fila_e_mantem_ordem(self):
        gravar(
            vaga("antiga", publicada_em=antes(5), encontrada_em=antes(5)),
            vaga("nova", publicada_em=antes(1), encontrada_em=antes(1)),
            vaga("tres_falhas", publicada_em=antes(0), leitura_tentativas=3),
            vaga("fora_ar", publicada_em=antes(0), fora_do_ar_em="2026-06-30T10:00:00"),
            vaga("outra_plat", plataforma="Indeed", publicada_em=antes(0)),
        )
        ids = [v["id"] for v in banco.pendentes_de_descricao("LinkedIn")]
        self.assertEqual(ids, ["nova", "antiga"])

    def test_limpeza_automatica_filtra_pendentes(self):
        gravar(
            vaga("velha", encontrada_em=antes(20)),
            vaga("nova", encontrada_em=antes(3)),
        )
        filtros.salvar_limpeza_automatica({"ligada": True, "dias": 15})
        ids = [v["id"] for v in banco.pendentes_de_descricao("LinkedIn")]
        self.assertEqual(ids, ["nova"])


class TestFilaLeitura(Base):
    def test_filtros_e_ordem_mais_antiga_primeiro(self):
        gravar(
            vaga("v_meio", encontrada_em=antes(5), criada_em=f"{antes(5)}T12:00:00"),
            vaga("v_antiga", encontrada_em=antes(10), criada_em=f"{antes(10)}T08:00:00"),
            vaga("v_sem_encontrada", encontrada_em=None, criada_em=f"{antes(7)}T09:00:00"),
            vaga("v_nova", encontrada_em=antes(1), criada_em=f"{antes(1)}T10:00:00", descricao_pendente=False),
            vaga("v_com_etapa", etapa="salva", encontrada_em=antes(12)),
            vaga("v_arquivada", arquivada_em="2026-06-29T10:00:00", encontrada_em=antes(12)),
            vaga("v_triagem_fora", triagem="fora", encontrada_em=antes(12)),
            vaga("v_triagem_seguir", triagem="seguir", encontrada_em=antes(12)),
            vaga("v_com_desc", descricao="Descrição preenchida", encontrada_em=antes(12)),
            vaga("v_outra_plat", plataforma="Indeed", encontrada_em=antes(12)),
            vaga("v_tres_falhas", leitura_tentativas=3, encontrada_em=antes(12)),
            vaga("v_fora_ar", fora_do_ar_em="2026-06-29T10:00:00", encontrada_em=antes(12)),
        )
        ids = [v["id"] for v in banco.fila_leitura("LinkedIn", AGORA)]
        self.assertEqual(ids, ["v_antiga", "v_sem_encontrada", "v_meio", "v_nova"])

    def test_espera_de_duas_horas(self):
        gravar(
            vaga("ha_1h", encontrada_em=antes(5), leitura_tentativas=1,
                 leitura_tentada_em=(AGORA - timedelta(hours=1)).isoformat(timespec="seconds")),
            vaga("ha_1h59", encontrada_em=antes(4), leitura_tentativas=1,
                 leitura_tentada_em=(AGORA - timedelta(hours=1, minutes=59)).isoformat(timespec="seconds")),
            vaga("ha_2h", encontrada_em=antes(3), leitura_tentativas=1,
                 leitura_tentada_em=(AGORA - timedelta(hours=2)).isoformat(timespec="seconds")),
            vaga("ha_3h", encontrada_em=antes(2), leitura_tentativas=2,
                 leitura_tentada_em=(AGORA - timedelta(hours=3)).isoformat(timespec="seconds")),
        )
        ids = [v["id"] for v in banco.fila_leitura("LinkedIn", AGORA)]
        self.assertEqual(ids, ["ha_2h", "ha_3h"])


class TestFalhaForaDoArELimpezaDeCampos(Base):
    def test_registrar_falha_leitura(self):
        gravar(vaga("v1", descricao_pendente=True))
        t1 = AGORA - timedelta(hours=3)
        t2 = AGORA - timedelta(hours=1)
        banco.registrar_falha_leitura("v1", t1)
        doc = banco.obter("v1")
        self.assertEqual(doc["leitura_tentativas"], 1)
        self.assertEqual(doc["leitura_tentada_em"], t1.isoformat(timespec="seconds"))
        self.assertTrue(doc["descricao_pendente"])

        banco.registrar_falha_leitura("v1", t2)
        doc = banco.obter("v1")
        self.assertEqual(doc["leitura_tentativas"], 2)
        self.assertEqual(doc["leitura_tentada_em"], t2.isoformat(timespec="seconds"))
        self.assertTrue(doc["descricao_pendente"])

        # vaga inexistente: não faz nada
        banco.registrar_falha_leitura("nao-existe", AGORA)
        self.assertIsNone(banco.obter("nao-existe"))

    def test_marcar_fora_do_ar(self):
        gravar(vaga("v1", descricao_pendente=True))
        banco.marcar_fora_do_ar("v1")
        doc = banco.obter("v1")
        self.assertTrue(doc.get("fora_do_ar_em"))
        self.assertNotIn("descricao_pendente", doc)
        self.assertEqual(banco.fila_leitura("LinkedIn", AGORA), [])
        self.assertEqual(banco.pendentes_de_descricao("LinkedIn"), [])

        # vaga inexistente: não faz nada
        banco.marcar_fora_do_ar("nao-existe")
        self.assertIsNone(banco.obter("nao-existe"))

    def test_completar_descricao_limpa_campos_so_com_texto(self):
        gravar(
            vaga("v_com_texto", leitura_tentativas=2, leitura_tentada_em="2026-06-30T08:00:00",
                 fora_do_ar_em="2026-06-30T09:00:00"),
            vaga("v_vazio", leitura_tentativas=2, leitura_tentada_em="2026-06-30T08:00:00",
                 fora_do_ar_em="2026-06-30T09:00:00"),
        )
        banco.completar_descricao("v_com_texto", "Descrição completa da vaga de analista.")
        doc = banco.obter("v_com_texto")
        self.assertNotIn("leitura_tentativas", doc)
        self.assertNotIn("leitura_tentada_em", doc)
        self.assertNotIn("fora_do_ar_em", doc)

        banco.completar_descricao("v_vazio", "")
        vazio = banco.obter("v_vazio")
        self.assertEqual(vazio.get("leitura_tentativas"), 2)
        self.assertEqual(vazio.get("leitura_tentada_em"), "2026-06-30T08:00:00")
        self.assertEqual(vazio.get("fora_do_ar_em"), "2026-06-30T09:00:00")

    def test_colar_descricao_limpa_campos(self):
        gravar(
            vaga("v_colada", leitura_tentativas=3, leitura_tentada_em="2026-06-30T08:00:00",
                 fora_do_ar_em="2026-06-30T09:00:00"),
        )
        banco.colar_descricao("v_colada", "Texto completo da vaga colado manualmente pelo candidato com mais de 50 caracteres.")
        doc = banco.obter("v_colada")
        self.assertNotIn("leitura_tentativas", doc)
        self.assertNotIn("leitura_tentada_em", doc)
        self.assertNotIn("fora_do_ar_em", doc)


if __name__ == "__main__":
    unittest.main()
