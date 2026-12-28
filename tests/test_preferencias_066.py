"""Preferências novas da spec 066 em filtros.py: agendamento.completar e limpeza_automatica."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ)]
import filtros  # noqa: E402


class TestPreferencias066(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = Path(self.tmp.name) / "config.json"
        self.config.write_text(json.dumps({"termos": ["analista"], "limpeza": {"fora": {"ligado": False}}}),
                               encoding="utf-8")
        p = mock.patch.object(filtros, "CONFIG", self.config)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def test_padroes_em_efetivos(self):
        ef = filtros.efetivos({})
        self.assertFalse(ef["agendamento"]["completar"])
        self.assertEqual(ef["limpeza_automatica"], {"ligada": False, "dias": 15})

    def test_agendamento_completar_leitura_validacao_e_gravacao(self):
        self.assertTrue(filtros.efetivos({"agendamento": {"completar": True}})["agendamento"]["completar"])
        self.assertFalse(filtros.efetivos({"agendamento": {"completar": "sim"}})["agendamento"]["completar"])
        self.assertTrue(filtros.validar_agendamento({"completar": True})["completar"])

        filtros.salvar_agendamento({"completar": True})
        filtros.salvar_agendamento({"horario": "09:00"})  # ausente fica como está
        cfg = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(cfg["agendamento"],
                         {"ligado": False, "horario": "09:00", "continuar": False, "completar": True})

    def test_limpeza_automatica_fora_do_formato_fica_no_padrao(self):
        self.assertEqual(filtros.efetivos({"limpeza_automatica": "nao"})["limpeza_automatica"],
                         {"ligada": False, "dias": 15})
        self.assertEqual(
            filtros.efetivos({"limpeza_automatica": {"ligada": "sim", "dias": 0}})["limpeza_automatica"],
            {"ligada": False, "dias": 15},
        )
        self.assertEqual(
            filtros.efetivos({"limpeza_automatica": {"ligada": True, "dias": 400}})["limpeza_automatica"],
            {"ligada": True, "dias": 15},
        )
        self.assertEqual(
            filtros.efetivos({"limpeza_automatica": {"ligada": True, "dias": True}})["limpeza_automatica"],
            {"ligada": True, "dias": 15},
        )

    def test_salvar_limpeza_automatica_mantem_campos_e_valida(self):
        res = filtros.salvar_limpeza_automatica({"ligada": True})
        self.assertEqual(res, {"ligada": True, "dias": 15})

        res2 = filtros.salvar_limpeza_automatica({"dias": 30})
        self.assertEqual(res2, {"ligada": True, "dias": 30})

        cfg = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(cfg["limpeza_automatica"], {"ligada": True, "dias": 30})
        self.assertEqual(cfg["termos"], ["analista"])
        self.assertEqual(cfg["limpeza"], {"fora": {"ligado": False}})

    def test_salvar_limpeza_automatica_valores_invalidos(self):
        with self.assertRaises(ValueError):
            filtros.salvar_limpeza_automatica("nao")
        for ruim in (0, -1, 366, "abc", None, True):
            with self.assertRaises(ValueError):
                filtros.salvar_limpeza_automatica({"dias": ruim})

    def test_salvar_limpeza_e_salvar_filtros_preservam_limpeza_automatica(self):
        filtros.salvar_limpeza_automatica({"ligada": True, "dias": 20})

        filtros.salvar_limpeza({"fora": {"ligado": False, "dias": 45}})
        cfg = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(cfg["limpeza_automatica"], {"ligada": True, "dias": 20})

        filtros.salvar({**filtros.efetivos(filtros.ler_config()), "termos": ["engenheiro"]})
        cfg = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(cfg["limpeza_automatica"], {"ligada": True, "dias": 20})
        self.assertNotIn("limpeza_automatica", filtros.validar({**filtros.efetivos(cfg), "termos": ["engenheiro"]}))


if __name__ == "__main__":
    unittest.main()
