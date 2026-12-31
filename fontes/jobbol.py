"""Fonte Jobbol: leitura pública das vagas recentes, com pausa e espera após bloqueios."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlsplit

from . import _comum, link

NOME = "jobbol"
PLATAFORMA = "Jobbol"
AREAS = ("nacional",)
AGENTE = _comum.AGENTE
TERMOS = ("Os termos do Jobbol proíbem acesso automatizado; não há API oficial. Só a primeira página, com as 20 "
          "vagas mais recentes de cada consulta, é lida. Há pausa e espera no bloqueio.")

SITE = "https://www.jobbol.com.br/"
MAX_DESCRICOES = 20
PAUSA = (5.0, 10.0)
VAR_PAUSA = "JOBBOL_PAUSA"
PAUSA_MIN, PAUSA_FAIXA = 3.0, 5.0
VAR_ESPERA = "JOBBOL_ESPERA"
ARQ_ESPERA = Path(__file__).resolve().parent.parent / ".cache" / "jobbol-espera.json"
LIMITE_DESCRICAO = 12000
BLOQUEIO = "o Jobbol limitou as consultas"
ILEGIVEL = "não consegui ler as vagas do Jobbol (a página pode ter mudado)"
VAGA = re.compile(r"^https?://(?:www\.)?jobbol\.com\.br/vaga/(\d+)(?:-[^/?#]*)?(?:\?[^#]*)?(?:#.*)?$", re.I)
CAMINHO_VAGA = re.compile(r"^/vaga/(\d+)(?:-[^/?#]*)?/?$", re.I)

_estado = {"bloqueado": False, "ultimo": None, "listas": {}, "pausa": None, "avisou_espera": False,
           "avisou_20": False}


def _esquecer() -> None:
    _estado.update(bloqueado=False, listas={}, pausa=None, avisou_espera=False, avisou_20=False)


_comum.AO_ESQUECER.append(_esquecer)


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def pausa() -> dict:
    """A pausa entre os pedidos: o padrão ou JOBBOL_PAUSA do .env."""
    return _comum.pausa_do_env(VAR_PAUSA, PAUSA, PAUSA_MIN, faixa=PAUSA_FAIXA)


def aviso_pausa(consultas: int) -> str | None:
    """Aviso do começo da busca com JOBBOL_PAUSA definida."""
    return _comum.aviso_pausa(PLATAFORMA, "no Jobbol", VAR_PAUSA, pausa(),
                              consultas + MAX_DESCRICOES if consultas else 0)


def _pausar() -> None:
    if _estado["pausa"] is None:
        _estado["pausa"] = pausa()["faixa"]
    _comum.pausar(_estado, _estado["pausa"])


def duracao_espera() -> timedelta:
    """Quanto tempo o Jobbol fica fora depois do bloqueio."""
    return _comum.espera_do_env(VAR_ESPERA)["duracao"]


def espera(agora: datetime | None = None) -> dict | None:
    """{"ate", "motivo"} enquanto durar a espera após o bloqueio."""
    return _comum.ler_espera(ARQ_ESPERA, duracao_espera(), agora)


def parada() -> bool:
    """Verdadeiro após bloqueio nesta busca ou enquanto durar a espera."""
    return _estado["bloqueado"] or espera() is not None


def _bloquear(motivo: str) -> _comum.FonteErro:
    _estado.update(bloqueado=True, avisou_espera=True)
    ate = (_comum.gravar_espera(ARQ_ESPERA, motivo) + duracao_espera()).isoformat(timespec="minutes")
    return _comum.FonteErro(f"{BLOQUEIO} ({motivo}); em espera até {_comum.ate_quando(ate)}")


def _baixar(url: str) -> str:
    try:
        return _comum.baixar_pagina(url, "o Jobbol", _pausar, _bloquear, sinais_login=("/login",))
    except _comum.FonteErro as e:
        if e.codigo == 401:
            raise _bloquear("código 401") from None
        raise


class _Cards(HTMLParser):
    """Extrai os campos de cada article.card-vaga."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cards: list[dict] = []
        self.card: dict | None = None
        self.stack: list[tuple[str, set[str]]] = []
        self.captura: tuple[str, str, list[str]] | None = None
        self.span: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = set((a.get("class") or "").split())
        if tag == "article" and "card-vaga" in classes:
            self.card = {"id": a.get("data-id-vaga") or "", "meta": []}
            self.cards.append(self.card)
        if self.card is None:
            return
        self.stack.append((tag, classes))
        if tag == "h3" and "vaga-titulo" in classes:
            self.captura = (tag, "titulo", [])
        elif tag == "p" and "vaga-empresa" in classes:
            self.captura = (tag, "empresa", [])
        elif tag == "a" and a.get("href"):
            partes = urlsplit(a["href"])
            host_ok = not partes.netloc or partes.hostname in ("jobbol.com.br", "www.jobbol.com.br")
            if host_ok and CAMINHO_VAGA.fullmatch(partes.path):
                self.card["href"] = partes.path
        elif tag == "span" and any(t == "div" and "vaga-meta" in c for t, c in self.stack[:-1]):
            self.span = []

    def handle_endtag(self, tag):
        if self.card is None:
            return
        if tag == "span" and self.span is not None:
            self.card["meta"].append(" ".join("".join(self.span).split()))
            self.span = None
        if self.captura and self.captura[0] == tag:
            self.card[self.captura[1]] = " ".join("".join(self.captura[2]).split())
            self.captura = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break
        if tag == "article":
            self.card = None

    def handle_data(self, data):
        if self.span is not None:
            self.span.append(data)
        if self.captura:
            self.captura[2].append(data)


_MESES = {"janeiro": 1, "fevereiro": 2, "marco": 3, "abril": 4, "maio": 5, "junho": 6,
          "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}


_MODELOS = {"presencial": "presencial", "hibrido": "hibrido", "hibrida": "hibrido",
            "remoto": "remoto", "remota": "remoto"}


def _data(texto: str) -> str | None:
    m = re.fullmatch(r"(\d{1,2}) de ([a-z]+)", _comum._norm(texto))
    if not m or m.group(2) not in _MESES:
        return None
    ano = _agora().astimezone().year
    try:
        data = datetime(ano, _MESES[m.group(2)], int(m.group(1))).date()
    except ValueError:
        return None
    if data > _agora().astimezone().date():
        try:
            data = data.replace(year=ano - 1)
        except ValueError:
            return None
    return data.isoformat()


def _ler_card(c: dict) -> dict | None:
    bruto_id = str(c.get("id") or "").strip()
    href = str(c.get("href") or "").strip()
    m = CAMINHO_VAGA.fullmatch(urlsplit(href).path)
    if not bruto_id.isdigit() or not m or m.group(1) != bruto_id:
        return None
    # cada texto é reconhecido pelo conteúdo, não pela posição: um card pode vir sem um deles
    local_bruto, modelo, data = "", None, None
    for texto in c.get("meta") or []:
        chave = _comum._norm(texto)
        if chave in _MODELOS:
            modelo = _MODELOS[chave]
        elif re.fullmatch(r"\d{1,2} de [a-z]+", chave):
            data = _data(texto)
        elif not local_bruto:
            local_bruto = " ".join(str(texto).split())
    varias = bool(re.search(r"\s+e mais \d+ cidades?\s*$", local_bruto, re.I))
    local = re.sub(r"\s+e mais \d+ cidades?\s*$", "", local_bruto, flags=re.I).strip()
    vaga = {
        "id": _comum.ident(NOME, bruto_id), "plataforma": PLATAFORMA,
        "titulo": " ".join(str(c.get("titulo") or "").split()),
        "empresa": " ".join(str(c.get("empresa") or "").split()) or "Empresa não informada",
        "local": local, "remoto": modelo == "remoto", "publicada_em": data,
        "url": urljoin(SITE, urlsplit(href)._replace(query="", fragment="").geturl()),
        "url_candidatura": None, "salario": None, "tipo": None, "descricao": "",
        "_varias_cidades": varias,
    }
    if modelo:
        vaga["modelo_trabalho"] = modelo
    return vaga


def _cards(pagina: str) -> tuple[list[dict], int]:
    p = _Cards()
    p.feed(pagina)
    p.close()
    vagas, vistos = [], set()
    for c in p.cards:
        vaga = _ler_card(c)
        if not vaga or not vaga["titulo"] or vaga["id"] in vistos:
            continue
        vistos.add(vaga["id"])
        vagas.append(vaga)
    return vagas, len(p.cards)


def ler_lista(pagina: str) -> list[dict]:
    """Lê os cards da página sem descrição."""
    return [{k: v for k, v in vaga.items() if k != "_varias_cidades"} for vaga in _cards(pagina)[0]]


def url_lista(consulta: dict) -> str:
    """URL da primeira página para uma consulta, sem os caminhos de paginação."""
    cargo = str(consulta.get("termo") or "").replace('"', "").strip()
    params = [("cargo", cargo)]
    if consulta.get("cidade"):
        params.append(("cidade", str(consulta["cidade"])))
        estado = str(consulta.get("estado") or "").strip()
        if estado:
            uf = estado.upper() if len(estado) == 2 else next(
                (sigla for sigla, nome in _comum.UFS.items() if _comum._norm(nome) == _comum._norm(estado)), estado)
            params.append(("estado", uf))
    elif consulta.get("remoto"):
        params.append(("modalidade", "Remota"))
    params.append(("sort", "data_desc"))
    return f"{SITE}pesquisa-vagas?{urlencode(params)}"


def _metadados(pagina: str) -> dict | None:
    marcador = re.search(r"window\.__JB_SSR_LISTA\s*=\s*", pagina)
    if not marcador:
        return None
    try:
        dados, _ = json.JSONDecoder().raw_decode(pagina[marcador.end():])
    except (ValueError, TypeError):
        return None
    return dados if isinstance(dados, dict) else None


def _limite(horas: int) -> str:
    return (_agora() - timedelta(days=max(1, -(-int(horas or 24) // 24)))).date().isoformat()


def _atende(vaga: dict, consulta: dict, limite: str) -> bool:
    if not _comum.bate_cargo(vaga["titulo"], consulta.get("termo", "")):
        return False
    if vaga.get("publicada_em") and vaga["publicada_em"] < limite:
        return False
    modelos = consulta.get("modelos") or []
    modelo = vaga.get("modelo_trabalho")
    if modelos and modelo and modelo not in modelos:
        return False
    if consulta.get("remoto"):
        return modelo == "remoto"
    if consulta.get("cidade"):
        if modelo == "remoto":
            return False
        if vaga.get("_varias_cidades"):
            return True
        cidade, _, uf = str(vaga.get("local") or "").rpartition(", ")
        return _comum.na_regiao(cidade, uf, consulta)
    return True


def _consultar(url: str) -> tuple[list[dict], dict | None, str | None, int]:
    if url in _estado["listas"]:
        vagas, meta, erro, total_cards = _estado["listas"][url]
        return vagas, meta, None, total_cards
    try:
        pagina = _baixar(url)
    except _comum.FonteErro as e:
        _estado["listas"][url] = ([], None, str(e), 0)
        return [], None, str(e), 0
    vagas, total_cards = _cards(pagina)
    meta = _metadados(pagina)
    total = meta.get("total", 0) if meta else 0
    erro = ILEGIVEL if not vagas and (meta is None or isinstance(total, (int, float)) and total > 0) else None
    _estado["listas"][url] = (vagas, meta, erro, total_cards)
    return vagas, meta, erro, total_cards


def buscar(consulta: dict, horas: int, por_termo: int) -> tuple[list[dict], list[str]]:
    if consulta.get("pais") != "brazil":
        return [], []
    e = espera()
    if e:
        if _estado["avisou_espera"]:
            return [], []
        _estado["avisou_espera"] = True
        return [], [f"{PLATAFORMA} em espera até {_comum.ate_quando(e['ate'])} ({e['motivo']}); a busca seguiu sem ele"]
    url = url_lista(consulta)
    cache_hit = url in _estado["listas"]
    if _estado["bloqueado"] and not cache_hit:
        return [], []
    vagas, meta, erro, total_cards = _consultar(url)
    limite = _limite(horas)
    achadas = [dict(v) for v in vagas if _atende(v, consulta, limite)]
    avisos = [erro] if erro and not cache_hit else []
    datas_na_janela = [v.get("publicada_em") for v in vagas]
    total = meta.get("total", 0) if meta else 0
    if (not _estado["avisou_20"] and meta and isinstance(total, (int, float)) and total > 20 and total_cards == 20
            and len(datas_na_janela) == 20 and all(d and d >= limite for d in datas_na_janela)
            and meta.get("resgate") is None and meta.get("local_nao_resolvido") is None):
        _estado["avisou_20"] = True
        avisos.append(f"o Jobbol só mostra as 20 vagas mais recentes por consulta; pode haver outras para "
                      f"{str(consulta.get('termo') or '').replace(chr(34), '').strip()}")
    return [{k: v for k, v in vaga.items() if k != "_varias_cidades"}
            for vaga in achadas[:max(1, por_termo)]], avisos


def descrever(vaga: dict) -> str:
    """Lê a descrição estruturada da página de vaga do Jobbol."""
    if parada():
        return vaga.get("descricao") or ""
    url = str(vaga.get("url") or "")
    if not VAGA.fullmatch(url):
        raise _comum.FonteErro("link de vaga do Jobbol inesperado")
    lida = link.extrair_jobposting(_baixar(url), PLATAFORMA)
    return (lida.get("descricao") or vaga.get("descricao") or "")[:LIMITE_DESCRICAO]


def id_do_link(url: str) -> str | None:
    """O id da vaga a partir de um link jobbol.com.br válido."""
    m = VAGA.fullmatch(str(url or "").strip())
    return _comum.ident(NOME, m.group(1)) if m else None
