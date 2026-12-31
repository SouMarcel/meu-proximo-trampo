"""Testes da fonte Jobbol com amostras locais, sem rede."""
import shutil
import sys
import tempfile
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "dash")]
import banco  # noqa: E402
import filtros  # noqa: E402
from candidatura import dominios  # noqa: E402
from fontes import _comum, jobbol, link  # noqa: E402

DADOS = Path(__file__).resolve().parent / "dados" / "jobbol"
LISTA = (DADOS / "busca.html").read_text(encoding="utf-8")
VAZIA = (DADOS / "vazia.html").read_text(encoding="utf-8")
VAGA = (DADOS / "vaga.html").read_text(encoding="utf-8")
HOJE = datetime(2026, 12, 31, 15, tzinfo=timezone.utc)


def consulta(termo="Analista", cidade=None, estado=None, remoto=False, modelos=None):
    return {"termo": termo, "pais": "brazil", "cidade": cidade, "estado": estado, "remoto": remoto,
            "modelos": modelos or ["presencial", "hibrido", "remoto"]}


def cartao(numero, titulo="Analista de Dados", local="São Paulo, SP", modelo="Presencial", data="30 de Dezembro"):
    return (f'<article class="card-vaga" data-id-vaga="{numero}"><h3 class="vaga-titulo">{titulo}</h3>'
            f'<p class="vaga-empresa">Empresa {numero}</p><div class="vaga-meta"><span>{local}</span><span>{modelo}'
            f'</span><span>{data}</span></div><a href="/vaga/{numero}-vaga?cidade=1">Vaga</a></article>')


def pagina_cartoes(cartoes, total=None):
    n = len(cartoes) if total is None else total
    return (f'<script>window.__JB_SSR_LISTA = {{"proximo":20,"total":{n},"local_nao_resolvido":null,'
            f'"resgate":null,"vazia":false}};</script>{"".join(cartoes)}')


class SemRede(unittest.TestCase):
    def setUp(self):
        _comum.esquecer()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for p in (mock.patch.object(jobbol, "PAUSA", (0, 0)),
                  mock.patch.object(jobbol.time, "sleep"),
                  mock.patch.object(jobbol, "_agora", return_value=HOJE),
                  mock.patch.object(jobbol, "ARQ_ESPERA", self.tmp / "jobbol-espera.json")):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(_comum.esquecer)

    def respostas(self, fn=lambda _: LISTA):
        self.urls = []

        def baixar(url):
            self.urls.append(url)
            return fn(url)
        p = mock.patch.object(jobbol, "_baixar", side_effect=baixar)
        p.start()
        self.addCleanup(p.stop)

    def abridor(self, status=None, final_url=None):
        self.pedidos = []

        def abrir(req, timeout=None):
            self.pedidos.append(req)
            if status:
                raise urllib.error.HTTPError(req.full_url, status, "x", {}, None)
            resp = mock.MagicMock()
            resp.__enter__.return_value = resp
            resp.read.return_value = LISTA.encode()
            resp.headers.get_content_charset.return_value = "utf-8"
            resp.geturl.return_value = final_url or req.full_url
            return resp
        p = mock.patch.object(_comum.urllib.request, "urlopen", side_effect=abrir)
        p.start()
        self.addCleanup(p.stop)


class TestLeitura(SemRede):
    def test_campos_e_data_na_virada_do_ano(self):
        janeiro = datetime(2027, 1, 5, 12, tzinfo=timezone.utc)
        with mock.patch.object(jobbol, "_agora", return_value=janeiro):
            vagas = jobbol.ler_lista(LISTA)
        self.assertEqual([v["id"] for v in vagas], [f"jobbol-{n}" for n in range(1001, 1006)])
        self.assertEqual((vagas[0]["titulo"], vagas[0]["empresa"], vagas[0]["local"], vagas[0]["modelo_trabalho"],
                          vagas[0]["remoto"], vagas[0]["publicada_em"], vagas[0]["url"]),
                         ("Analista de Testes", "Empresa Alfa", "Curitiba, PR", "presencial", False,
                          "2026-12-30", "https://www.jobbol.com.br/vaga/1001-analista-de-testes"))
        self.assertTrue(vagas[2]["remoto"])
        self.assertEqual(vagas[2]["local"], "São Paulo, SP")
        self.assertEqual((vagas[0]["salario"], vagas[0]["tipo"], vagas[0]["url_candidatura"]), (None, None, None))
        self.assertEqual(vagas[3]["modelo_trabalho"], "hibrido")
        self.assertEqual(vagas[0]["publicada_em"], "2026-12-30")

    def test_datas_na_virada_do_ano(self):
        with mock.patch.object(jobbol, "_agora", return_value=datetime(2027, 1, 5, tzinfo=timezone.utc)):
            datas = [v["publicada_em"] for v in jobbol.ler_lista(LISTA)]
        self.assertEqual(datas[3], "2026-12-28")

    def test_card_incompleto_nao_desloca_os_campos(self):
        base = ('<article class="card-vaga" data-id-vaga="{n}"><h3 class="vaga-titulo">Analista</h3>'
                '<div class="vaga-meta">{spans}</div><a href="/vaga/{n}-x">Vaga</a></article>')
        casos = {1: ["Curitiba, PR", "30 de Dezembro"], 2: ["Presencial", "30 de Dezembro"],
                 3: ["Curitiba, PR", "Remota"], 4: []}
        pagina = "".join(base.format(n=n, spans="".join(f"<span>{t}</span>" for t in ts)) for n, ts in casos.items())
        lidas = [(v["local"], v.get("modelo_trabalho"), v["publicada_em"]) for v in jobbol.ler_lista(pagina)]
        self.assertEqual(lidas, [("Curitiba, PR", None, "2026-12-30"), ("", "presencial", "2026-12-30"),
                                 ("Curitiba, PR", "remoto", None), ("", None, None)])

    def test_urls_das_consultas(self):
        pais = jobbol.url_lista(consulta('"analista de dados"'))
        cidade = jobbol.url_lista(consulta(cidade="Curitiba", estado="Paraná"))
        remoto = jobbol.url_lista(consulta(remoto=True, modelos=["remoto"]))
        self.assertEqual(parse_qs(urlsplit(pais).query), {"cargo": ["analista de dados"], "sort": ["data_desc"]})
        self.assertEqual(parse_qs(urlsplit(cidade).query),
                         {"cargo": ["Analista"], "cidade": ["Curitiba"], "estado": ["PR"], "sort": ["data_desc"]})
        self.assertEqual(parse_qs(urlsplit(remoto).query),
                         {"cargo": ["Analista"], "modalidade": ["Remota"], "sort": ["data_desc"]})
        for url in (pais, cidade, remoto):
            self.assertNotIn("/assets/php/", url)
            self.assertNotIn("offset", url)

    def test_urls_separadas_nao_misturam_listas(self):
        remoto_html = pagina_cartoes([cartao(9001, modelo="Remota")])
        self.respostas(lambda url: remoto_html if "modalidade=Remota" in url else LISTA)
        remotas, _ = jobbol.buscar(consulta(remoto=True, modelos=["remoto"]), 168, 20)
        locais, _ = jobbol.buscar(consulta(cidade="Curitiba", estado="PR", modelos=["presencial", "hibrido"]),
                                  168, 20)
        self.assertEqual([v["id"] for v in remotas], ["jobbol-9001"])
        self.assertEqual([v["id"] for v in locais], ["jobbol-1001", "jobbol-1004"])
        self.assertEqual(len(set(self.urls)), 2)

    def test_filtros_de_titulo_janela_modelo_e_cidade(self):
        self.respostas()
        por_titulo, _ = jobbol.buscar(consulta("Analista de Testes", modelos=["presencial"]), 168, 20)
        self.assertEqual([v["id"] for v in por_titulo], ["jobbol-1001"])

        _comum.esquecer()
        self.respostas()
        recentes, _ = jobbol.buscar(consulta("Analista", modelos=["presencial"]), 24, 20)
        self.assertEqual([v["id"] for v in recentes], ["jobbol-1001"])

        _comum.esquecer()
        com_varias = LISTA.replace("Remota</span>", "Híbrida</span>", 1)
        self.respostas(lambda _: com_varias)
        cidade, _ = jobbol.buscar(consulta("Analista", cidade="São Paulo", estado="SP",
                                           modelos=["presencial", "hibrido"]), 168, 20)
        self.assertEqual([v["id"] for v in cidade], ["jobbol-1003"])
        self.assertNotIn("_varias_cidades", cidade[0])

    def test_aviso_das_vinte_vagas_uma_vez(self):
        html = pagina_cartoes([cartao(n) for n in range(1, 21)], total=30)
        self.respostas(lambda _: html)
        _, avisos1 = jobbol.buscar(consulta(), 168, 20)
        _, avisos2 = jobbol.buscar(consulta(), 168, 20)
        self.assertEqual(sum("só mostra as 20 vagas" in a for a in avisos1 + avisos2), 1)
        self.assertEqual(len(self.urls), 1)

        _comum.esquecer()
        incompleta = pagina_cartoes([cartao(n) for n in range(1, 21)], total=30).replace(
            '"resgate":null', '"resgate":true')
        self.respostas(lambda _: incompleta)
        _, avisos = jobbol.buscar(consulta(), 168, 20)
        self.assertFalse(any("só mostra as 20 vagas" in a for a in avisos))

    def test_pagina_mudada_e_lista_vazia(self):
        for pagina in ("<html><body>mudou</body></html>",
                       '<script>window.__JB_SSR_LISTA = {"total":5};</script>'):
            _comum.esquecer()
            self.respostas(lambda _, pagina=pagina: pagina)
            vagas, erros = jobbol.buscar(consulta(), 168, 20)
            self.assertEqual(vagas, [])
            self.assertEqual(erros, [jobbol.ILEGIVEL])
        _comum.esquecer()
        self.respostas(lambda _: VAZIA)
        self.assertEqual(jobbol.buscar(consulta(), 168, 20), ([], []))

    def test_ignora_consulta_fora_do_brasil(self):
        self.respostas()
        self.assertEqual(jobbol.buscar({**consulta(), "pais": "usa"}, 168, 20), ([], []))
        self.assertEqual(self.urls, [])


class TestBloqueio(SemRede):
    def test_bloqueios_http_e_login_entram_em_espera_sem_repetir(self):
        casos = [(401, None), (403, None), (429, None), (503, None), (None, "https://www.jobbol.com.br/login")]
        for i, (status, final_url) in enumerate(casos):
            with self.subTest(status=status, final_url=final_url):
                _comum.esquecer()
                jobbol.ARQ_ESPERA = self.tmp / f"espera-{i}.json"
                self.abridor(status, final_url)
                primeira, erros = jobbol.buscar(consulta(), 168, 20)
                self.assertEqual(primeira, [])
                self.assertTrue(erros and erros[0].startswith(jobbol.BLOQUEIO), erros)
                self.assertIsNotNone(jobbol.espera())
                self.assertEqual(jobbol.buscar(consulta("Outro cargo"), 168, 20), ([], []))
                self.assertEqual(len(self.pedidos), 1)


class TestPausaEDescricao(SemRede):
    def test_pausa_padrao_valor_e_minimo(self):
        with mock.patch.object(jobbol, "PAUSA", (5, 10)), \
                mock.patch.object(_comum.segredos, "ler", return_value=None):
            self.assertEqual(jobbol.pausa()["faixa"], (5.0, 10.0))
        with mock.patch.object(jobbol, "PAUSA", (5, 10)), \
                mock.patch.object(_comum.segredos, "ler", return_value="9"):
            self.assertEqual(jobbol.pausa()["faixa"], (9.0, 14.0))
        with mock.patch.object(jobbol, "PAUSA", (5, 10)), \
                mock.patch.object(_comum.segredos, "ler", return_value="1"):
            self.assertEqual(jobbol.pausa()["faixa"], (3.0, 8.0))

    def test_descrever_e_id_do_link(self):
        vaga = jobbol.ler_lista(LISTA)[0]
        with mock.patch.object(jobbol, "_baixar", return_value=VAGA):
            self.assertIn("Escrever casos de teste", jobbol.descrever(vaga))
        url = "https://www.jobbol.com.br/vaga/1001-analista-de-testes?cidade=1"
        self.assertEqual(jobbol.id_do_link(url), "jobbol-1001")
        self.assertIsNone(jobbol.id_do_link("https://eviljobbol.com.br/vaga/1001-teste"))
        self.assertIsNone(jobbol.id_do_link("https://www.jobbol.com.br/pesquisa-vagas?cargo=analista"))
        with self.assertRaises(_comum.FonteErro):
            jobbol.descrever({**vaga, "url": "https://jobbol.com.br/pesquisa-vagas"})


class TestRegistro(SemRede):
    def test_desligado_por_padrao_e_registrado(self):
        self.assertIn(jobbol.NOME, filtros.FONTES_NAC)
        self.assertNotIn(jobbol.NOME, filtros.FONTES_PADRAO)
        self.assertIn(jobbol.PLATAFORMA, banco.PLATAFORMAS)
        self.assertEqual(link.plataforma("www.jobbol.com.br"), "Jobbol")

    def test_adicionar_vaga_usa_o_mesmo_id_e_se_identifica(self):
        pedidos = []

        def baixar(url, dados=None, cabecalhos=None):
            pedidos.append(cabecalhos)
            return VAGA

        with mock.patch.object(link, "_baixar", side_effect=baixar):
            vaga = link.ler("https://www.jobbol.com.br/vaga/1001-analista-de-testes")
        self.assertEqual((vaga["id"], vaga["plataforma"]), ("jobbol-1001", "Jobbol"))
        self.assertEqual(pedidos, [{"User-Agent": _comum.AGENTE}])

    def test_candidatura_assistida_bloqueada(self):
        situacao = dominios.situacao("https://www.jobbol.com.br/vaga/1001-x")
        self.assertFalse(situacao["permitido"])
        self.assertIn("Jobbol", situacao["bloqueado"])


if __name__ == "__main__":
    unittest.main()
