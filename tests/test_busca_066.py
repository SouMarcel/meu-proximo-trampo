"""Testes da spec 066 (T007): busca, Completar descrições, retomadas e Forçar verificar."""
import json
import shutil
import sys
import tempfile
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "dash"), str(Path(__file__).resolve().parent)]
import agendamento  # noqa: E402
import analise  # noqa: E402
import banco  # noqa: E402
import buscador  # noqa: E402
import filtros  # noqa: E402
import vagas  # noqa: E402
from fontes import _comum  # noqa: E402


def _vaga_banco(vid: str, plataforma: str = "FalsaA", publicada: str = "2026-12-20",
                pendente: bool = True, descricao: str = "") -> dict:
    doc = {
        "id": vid, "origem": "busca", "plataforma": plataforma,
        "titulo": f"Analista {vid}", "empresa": f"Empresa {vid}", "local": "Remoto", "remoto": True,
        "publicada_em": publicada, "url": f"https://exemplo.invalid/{vid}", "url_candidatura": None,
        "salario": None, "tipo": None, "descricao": descricao, "termos": ["analista"], "grupos": ["remoto"],
        "ids_relacionados": [], "outras_plataformas": [], "area": "nacional", "pais_vaga": None, "idioma": "pt",
        "analise_status": "sem_analise", "triagem": "pendente", "triada_em": None,
        "etapa": None, "etapa_em": None, "resultado": None, "anotacao": "",
        "busca_id": "20261220-080000", "encontrada_em": publicada,
        "criada_em": f"{publicada}T08:00:00", "atualizada_em": f"{publicada}T08:00:00",
    }
    if pendente:
        doc["descricao_pendente"] = True
    return doc


def _criar_fonte(nome: str, plataforma: str, max_descricoes: int | None = 10,
                 espera_val=None, descrever_fn=None, buscar_fn=None):
    chamadas = []
    descritas = []
    estado = {"parada": False}

    def descrever(v):
        descritas.append(v["id"])
        if descrever_fn is not None:
            return descrever_fn(v)
        return f"Descrição completa da vaga {v['id']}."

    def buscar(c, h, n):
        chamadas.append(dict(c))
        if buscar_fn is not None:
            return buscar_fn(c, h, n)
        return [], []

    ns = types.SimpleNamespace(
        NOME=nome,
        PLATAFORMA=plataforma,
        MAX_DESCRICOES=max_descricoes,
        COM_DESCRICAO=False,
        CHAMADAS=chamadas,
        DESCRITAS=descritas,
        estado=estado,
        descrever=descrever,
        buscar=buscar,
        parada=lambda: estado["parada"],
        espera=(lambda: espera_val) if espera_val is not None else (lambda: None),
    )
    return ns


class Base066(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = {
            "fontes": ["fa"],
            "termos": ["analista"],
            "localidade": {"pais": "Brasil", "estado": "PR", "cidade": "Curitiba", "raio_km": 25},
            "modelos": {"remoto": True, "hibrido": False, "presencial": False},
            "empresas_excluir": [],
            "janela_horas": 168,
            "ia": {"provedor": "nenhum"},
            "agendamento": {"ligado": False, "horario": "08:00", "continuar": True, "completar": False},
        }
        self.config_arq = self.tmp / "config.json"
        self._salvar_cfg()
        self.patches = [
            mock.patch.object(vagas, "CACHE", self.tmp / ".cache"),
            mock.patch.object(banco, "ARQUIVO", self.tmp / "banco.db"),
            mock.patch.object(filtros, "CONFIG", self.config_arq),
            mock.patch.object(agendamento, "CACHE", self.tmp / ".cache"),
            mock.patch.object(agendamento, "ARQ_ESTADO", self.tmp / ".cache" / "agendamento.json"),
            mock.patch.object(agendamento, "ARQ_RETOMADAS", self.tmp / ".cache" / "retomadas.json"),
            mock.patch.object(buscador, "RAIZ", self.tmp),
            mock.patch.object(buscador, "PAUSA", 0),
            mock.patch.object(analise.FILA, "pedir", mock.Mock(return_value=True)),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _salvar_cfg(self):
        self.config_arq.write_text(json.dumps(self.cfg), encoding="utf-8")

    def _set_completar(self, ligado: bool):
        self.cfg["agendamento"]["completar"] = ligado
        self._salvar_cfg()


class TestLerDescricoesLoteEPausa(Base066):
    def test_completar_ligado_le_so_3_com_30s_entre_elas(self):
        self._set_completar(True)
        banco.inserir_vagas([_vaga_banco(f"fa-{i:02d}", "FalsaA", f"2026-12-{10 + i:02d}") for i in range(10)])
        tempos_leitura = []
        agora = [100.0]
        sleeps = []

        def dormir(s):
            sleeps.append(s)
            agora[0] += s

        fonte = _criar_fonte("fa", "FalsaA", max_descricoes=10,
                             descrever_fn=lambda v: (tempos_leitura.append(agora[0]), f"Desc {v['id']}")[1])
        conferencias = []
        with mock.patch.dict(vagas.FONTES, {"fa": fonte}):
            completadas = vagas.ler_descricoes(
                [], [], ["fa"], [], lambda e: None, lambda: conferencias.append(agora[0]),
                relogio=lambda: agora[0], dormir=dormir,
            )

        self.assertEqual(len(fonte.DESCRITAS), 3)
        self.assertEqual(len(completadas), 3)
        self.assertEqual(len(tempos_leitura), 3)
        self.assertGreaterEqual(tempos_leitura[1] - tempos_leitura[0], 30.0)
        self.assertGreaterEqual(tempos_leitura[2] - tempos_leitura[1], 30.0)
        self.assertAlmostEqual(sum(sleeps), 60.0, places=5)
        self.assertGreater(len(conferencias), 10)  # conferir() chamado durante a espera em passos curtos

    def test_espera_de_30s_e_interrompivel_por_conferir(self):
        self._set_completar(True)
        banco.inserir_vagas([_vaga_banco("fa-1"), _vaga_banco("fa-2")])
        agora = [0.0]

        def dormir(s):
            agora[0] += s

        def conferir():
            if agora[0] >= 5.0:
                raise vagas.Cancelada()

        fonte = _criar_fonte("fa", "FalsaA", max_descricoes=10)
        with mock.patch.dict(vagas.FONTES, {"fa": fonte}):
            with self.assertRaises(vagas.Cancelada):
                vagas.ler_descricoes([], [], ["fa"], [], lambda e: None, conferir,
                                     relogio=lambda: agora[0], dormir=dormir)
        self.assertEqual(fonte.DESCRITAS, ["fa-1"])
        self.assertLess(agora[0], 30.0)

    def test_completar_desligado_mantem_limite_e_sem_pausa_de_30s(self):
        self._set_completar(False)
        banco.inserir_vagas([_vaga_banco(f"fa-{i:02d}", "FalsaA", f"2026-12-{10 + i:02d}") for i in range(10)])
        sleeps = []
        fonte = _criar_fonte("fa", "FalsaA", max_descricoes=10)
        with mock.patch.dict(vagas.FONTES, {"fa": fonte}):
            completadas = vagas.ler_descricoes(
                [], [], ["fa"], [], lambda e: None, lambda: None,
                relogio=lambda: 0.0, dormir=sleeps.append,
            )
        self.assertEqual(len(fonte.DESCRITAS), 10)
        self.assertEqual(len(completadas), 10)
        self.assertEqual(sleeps, [])


class TestForaDoArEFalhaLeitura(Base066):
    def test_404_e_410_marcam_fora_do_ar_no_banco_e_em_candidata_nova(self):
        banco.inserir_vagas([_vaga_banco("fa-404"), _vaga_banco("fa-410")])
        nova_404 = {
            "id": "fa-nova-404", "titulo": "Analista Nova", "empresa": "Emp Nova", "local": "Remoto",
            "remoto": True, "publicada_em": "2026-12-27", "url": "https://exemplo.invalid/nova",
            "url_candidatura": None, "salario": None, "tipo": None, "descricao": "",
            "plataforma": "FalsaA", "termos": ["analista"], "grupos": ["remoto"],
            "ids_relacionados": [], "outras_plataformas": [],
        }

        def descrever(v):
            if v["id"] == "fa-410":
                raise _comum.FonteErro("removida", codigo=410)
            raise _comum.FonteErro("não encontrada", codigo=404)

        fonte = _criar_fonte("fa", "FalsaA", max_descricoes=10, descrever_fn=descrever)
        erros = []
        with mock.patch.dict(vagas.FONTES, {"fa": fonte}):
            completadas = vagas.ler_descricoes([nova_404], [], ["fa"], erros, lambda e: None, lambda: None)

        self.assertEqual(completadas, [])
        for vid in ("fa-404", "fa-410"):
            v = banco.obter(vid)
            self.assertTrue(v.get("fora_do_ar_em"))
            self.assertNotIn("descricao_pendente", v)
            self.assertIsNone(v.get("leitura_tentativas"))
        self.assertTrue(nova_404.get("fora_do_ar_em"))
        self.assertNotIn("descricao_pendente", nova_404)
        self.assertEqual(banco.pendentes_de_descricao("FalsaA"), [])

    def test_leitura_vazia_sem_bloqueio_registra_falha_e_mantem_pendente(self):
        banco.inserir_vagas([_vaga_banco("fa-vazia")])
        fonte = _criar_fonte("fa", "FalsaA", max_descricoes=10, descrever_fn=lambda v: "   ")
        with mock.patch.dict(vagas.FONTES, {"fa": fonte}):
            completadas = vagas.ler_descricoes([], [], ["fa"], [], lambda e: None, lambda: None)

        self.assertEqual(completadas, [])
        v = banco.obter("fa-vazia")
        self.assertTrue(v.get("descricao_pendente"))
        self.assertEqual(v.get("leitura_tentativas"), 1)
        self.assertTrue(v.get("leitura_tentada_em"))
        self.assertEqual(len(banco.pendentes_de_descricao("FalsaA")), 1)

    def test_descrever_uma_404_e_410_marca_fora_do_ar_e_devolve_vazia(self):
        banco.inserir_vagas([_vaga_banco("fa-404"), _vaga_banco("fa-410")])
        for vid, codigo in (("fa-404", 404), ("fa-410", 410)):
            fonte = _criar_fonte("fa", "FalsaA", max_descricoes=10,
                                 descrever_fn=lambda v, c=codigo: (_ for _ in ()).throw(_comum.FonteErro("gone", codigo=c)))
            with mock.patch.dict(vagas.FONTES, {"fa": fonte}):
                res = vagas.descrever_uma(vid)
            self.assertEqual(res, {"descricao": "", "motivo": "vazia"})
            v = banco.obter(vid)
            self.assertTrue(v.get("fora_do_ar_em"))
            self.assertNotIn("descricao_pendente", v)


class TestTravaExecutar(Base066):
    def test_executar_segura_trava_leitura_em_ler_descricoes(self):
        travada = []
        banco.inserir_vagas([_vaga_banco("fa-1")])
        fonte = _criar_fonte("fa", "FalsaA", max_descricoes=5,
                             descrever_fn=lambda v: (travada.append(vagas._LEITURA.locked()), "Texto")[1])
        with mock.patch.dict(vagas.FONTES, {"fa": fonte}):
            vagas.executar(self.cfg, filtros.efetivos(self.cfg), ["fa"], 10, pausa=0)
        self.assertEqual(travada, [True])
        self.assertFalse(vagas._LEITURA.locked())


class TestRetomadaComCompletar(Base066):
    def test_executar_retomada_com_completar_ligado_nao_puxa_pendentes_do_banco(self):
        self._set_completar(True)
        banco.inserir_vagas([_vaga_banco("fa-pend-1"), _vaga_banco("fa-pend-2")])
        fonte = _criar_fonte("fa", "FalsaA", max_descricoes=5)
        with mock.patch.dict(vagas.FONTES, {"fa": fonte}):
            r = vagas.executar(self.cfg, filtros.efetivos(self.cfg), ["fa"], 10, pausa=0,
                               so_consultas={"fa": []})
        self.assertEqual(fonte.DESCRITAS, [])
        self.assertEqual(r["descricoes_completadas"], [])

    def test_depois_da_busca_bloqueio_sem_faltaram_com_completar_nao_cria_retomada(self):
        agora = datetime(2026, 12, 28, 10, 0)
        resultado = {"rodaram": ["fa"], "bloqueados": ["fa"], "faltaram": {}}
        res = agendamento.depois_da_busca(
            retomadas={}, resultado=resultado, origem="pagina", agora=agora,
            continuar=True, rotulo=lambda n: "FalsaA", pendentes=lambda n: 5, completar=True,
        )
        self.assertEqual(res, {})

    def test_depois_da_busca_bloqueio_com_faltaram_cria_retomada_com_completar(self):
        agora = datetime(2026, 12, 28, 10, 0)
        resultado = {"rodaram": ["fa"], "bloqueados": ["fa"], "faltaram": {"fa": [{"termo": "analista"}]}}
        res = agendamento.depois_da_busca(
            retomadas={}, resultado=resultado, origem="pagina", agora=agora,
            continuar=True, rotulo=lambda n: "FalsaA", pendentes=lambda n: 0, completar=True,
        )
        self.assertIn("fa", res)
        self.assertEqual(res["fa"]["faltaram"], [{"termo": "analista"}])

    def test_depois_da_busca_retomada_sem_bloqueio_com_pendentes_remove_se_completar_ligado(self):
        agora = datetime(2026, 12, 28, 16, 0)
        anterior = {
            "fa": {
                "portal": "FalsaA", "origem_busca": "pagina",
                "criada_em": "2026-12-28T10:00", "proxima": "2026-12-28T16:00",
                "faltaram": [{"termo": "analista"}], "tentativas": 0,
            }
        }
        resultado = {"rodaram": ["fa"], "bloqueados": [], "faltaram": {}}
        res = agendamento.depois_da_busca(
            retomadas=anterior, resultado=resultado, origem="retomada", agora=agora,
            continuar=True, rotulo=lambda n: "FalsaA", pendentes=lambda n: 5, completar=True,
        )
        self.assertEqual(res, {})

    def test_registrar_retomadas_respeita_completar_do_config(self):
        self._set_completar(True)
        fonte = _criar_fonte("fa", "FalsaA", max_descricoes=5)
        resultado = {"rodaram": ["fa"], "bloqueados": ["fa"], "faltaram": {}}
        with mock.patch.dict(vagas.FONTES, {"fa": fonte}):
            ret = agendamento.registrar_retomadas(resultado, "pagina", filtros.efetivos(self.cfg),
                                                  gravado=True, agora=datetime(2026, 12, 28, 10, 0))
        self.assertEqual(ret["retomada_as"], None)
        self.assertEqual(agendamento.ler_retomadas(), {})


class TestCompletarPorPortal(Base066):
    def test_um_portal_em_espera_e_outro_livre_le_o_livre(self):
        banco.inserir_vagas([_vaga_banco("fa-1", "FalsaA"), _vaga_banco("fb-1", "FalsaB")])
        espera_a = {"ate": "2099-01-01T12:00", "motivo": "excesso de pedidos"}
        fa = _criar_fonte("fa", "FalsaA", max_descricoes=5, espera_val=espera_a)
        fb = _criar_fonte("fb", "FalsaB", max_descricoes=5, espera_val=None)
        with mock.patch.dict(vagas.FONTES, {"fa": fa, "fb": fb}), \
                mock.patch.object(vagas, "fontes_com_pendentes", return_value=["fa", "fb"]):
            r = vagas.completar_pendentes()
        self.assertEqual(fa.DESCRITAS, [])
        self.assertEqual(fb.DESCRITAS, ["fb-1"])
        self.assertEqual(r["completadas"], 1)
        self.assertEqual(r["restantes"], 1)
        self.assertEqual(len(r["espera"]), 1)

    def test_completar_iniciar_aceita_com_um_livre_e_recusa_quando_todos_com_pendencia_em_espera(self):
        banco.inserir_vagas([_vaga_banco("fa-1", "FalsaA"), _vaga_banco("fb-1", "FalsaB")])
        espera_a = {"ate": "2099-01-01T12:00", "motivo": "excesso de pedidos"}
        fa = _criar_fonte("fa", "FalsaA", max_descricoes=5, espera_val=espera_a)
        fb = _criar_fonte("fb", "FalsaB", max_descricoes=5, espera_val=None)
        with mock.patch.dict(vagas.FONTES, {"fa": fa, "fb": fb}), \
                mock.patch.object(vagas, "fontes_com_pendentes", return_value=["fa", "fb"]):
            c = buscador.Completar()
            estado = c.iniciar()
            c._thread.join(20)
            self.assertEqual(estado["situacao"], "lendo")
            self.assertEqual(fb.DESCRITAS, ["fb-1"])
            self.assertEqual(fa.DESCRITAS, [])
            # Agora só fa tem pendência, e fa está em espera -> deve recusar
            with self.assertRaises(buscador.BuscaRecusada):
                buscador.Completar().iniciar()


if __name__ == "__main__":
    unittest.main()
