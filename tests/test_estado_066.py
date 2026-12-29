"""Campos da spec 066 no estado do agendamento (GET /api/agendamento)."""
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_limpeza import Base, antes, banco, filtros, gravar, vaga

import agendador  # noqa: E402
import agendamento  # noqa: E402


class TestEstado(Base):
    def test_pendentes_e_proxima_limpeza(self):
        filtros.CONFIG.write_text('{"fontes": ["linkedin"], "limpeza_automatica": {"ligada": true, "dias": 90}}',
                                  encoding="utf-8")
        gravar(vaga("sem", plataforma="LinkedIn", descricao="", encontrada_em=antes(1, banco.hoje())),
               vaga("com", plataforma="LinkedIn"))
        with mock.patch.object(agendamento, "ARQ_ESTADO", self.tmp / "ag.json"):
            agendamento.gravar_estado({"limpeza": {"em": "2026-06-01T10:00:00", "removidas": 2, "nao_removidas": 0}})
            r = agendador.Agendador()._estado_066(datetime(2026, 6, 2, 10))
        self.assertEqual(r["leituras"]["pendentes"], 1)
        self.assertEqual(r["limpeza_automatica"]["proxima"], "2026-06-08T10:00:00")

    def test_proxima_leitura_espera_duas_horas_depois_da_busca(self):
        filtros.CONFIG.write_text('{"fontes": ["linkedin"]}', encoding="utf-8")
        gravar(vaga("sem", plataforma="LinkedIn", descricao="", encontrada_em=antes(1, banco.hoje())))
        with mock.patch.object(agendamento, "ARQ_ESTADO", self.tmp / "ag.json"), \
                mock.patch.object(agendador._vagas(), "ler_historico", return_value=[{"fim": "2026-06-02T09:00:00"}]), \
                mock.patch.object(agendador._vagas(), "fontes_em_espera", return_value=[]):
            agendamento.gravar_estado({"leituras": {"proxima": {"linkedin": "2026-06-02T08:55:00"}}})
            r = agendador.Agendador()._estado_066(datetime(2026, 6, 2, 10))
        self.assertEqual(r["leituras"]["proxima"], "2026-06-02T11:00:00")

    def test_proxima_leitura_nao_fica_antes_do_fim_da_espera_do_portal(self):
        filtros.CONFIG.write_text('{"fontes": ["linkedin"]}', encoding="utf-8")
        gravar(vaga("sem", plataforma="LinkedIn", descricao="", encontrada_em=antes(1, banco.hoje())))
        espera = [{"nome": "linkedin", "portal": "LinkedIn", "ate": "2026-06-02T17:59", "motivo": "429"}]
        with mock.patch.object(agendamento, "ARQ_ESTADO", self.tmp / "ag.json"), \
                mock.patch.object(agendador._vagas(), "ler_historico", return_value=[]), \
                mock.patch.object(agendador._vagas(), "fontes_em_espera", return_value=espera):
            agendamento.gravar_estado({"leituras": {"proxima": {"linkedin": "2026-06-02T11:59:10"}}})
            r = agendador.Agendador()._estado_066(datetime(2026, 6, 2, 12))
        self.assertEqual(r["leituras"]["proxima"], "2026-06-02T17:59")


if __name__ == "__main__":
    unittest.main()
