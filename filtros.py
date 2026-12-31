#!/usr/bin/env python3
"""Filtros da busca: o que buscar nos portais e o que fica fora dos critérios.

Lê e grava os filtros no config.json (o painel "Filtros da busca" do dashboard grava
por salvar()), monta as consultas de cada busca e diz por que uma vaga fura os
critérios do usuário. Só biblioteca padrão: é usado por vagas.py e por dash/servidor.py.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CONFIG = Path(os.environ.get("TRAMPO_CONFIG") or RAIZ / "config.json")
EXEMPLO = RAIZ / "config.exemplo.json"

# Países com site do Indeed: nome em português -> nome usado pelo python-jobspy
PAISES = {
    "África do Sul": "south africa", "Alemanha": "germany", "Arábia Saudita": "saudi arabia",
    "Argentina": "argentina", "Austrália": "australia", "Áustria": "austria", "Bahrein": "bahrain",
    "Bangladesh": "bangladesh", "Bélgica": "belgium", "Brasil": "brazil", "Bulgária": "bulgaria",
    "Canadá": "canada", "Catar": "qatar", "Chile": "chile", "China": "china", "Chipre": "cyprus",
    "Colômbia": "colombia", "Coreia do Sul": "south korea", "Costa Rica": "costa rica", "Croácia": "croatia",
    "Dinamarca": "denmark", "Egito": "egypt", "Emirados Árabes Unidos": "united arab emirates",
    "Equador": "ecuador", "Eslováquia": "slovakia", "Eslovênia": "slovenia", "Espanha": "spain",
    "Estados Unidos": "usa", "Estônia": "estonia", "Filipinas": "philippines", "Finlândia": "finland",
    "França": "france", "Grécia": "greece", "Holanda": "netherlands", "Hong Kong": "hong kong",
    "Hungria": "hungary", "Índia": "india", "Indonésia": "indonesia", "Irlanda": "ireland", "Israel": "israel",
    "Itália": "italy", "Japão": "japan", "Kuwait": "kuwait", "Letônia": "latvia", "Lituânia": "lithuania",
    "Luxemburgo": "luxembourg", "Malásia": "malaysia", "Malta": "malta", "Marrocos": "morocco",
    "México": "mexico", "Nigéria": "nigeria", "Noruega": "norway", "Nova Zelândia": "new zealand",
    "Omã": "oman", "Panamá": "panama", "Paquistão": "pakistan", "Peru": "peru", "Polônia": "poland",
    "Portugal": "portugal", "Reino Unido": "uk", "República Tcheca": "czech republic", "Romênia": "romania",
    "Singapura": "singapore", "Suécia": "sweden", "Suíça": "switzerland", "Tailândia": "thailand",
    "Taiwan": "taiwan", "Turquia": "türkiye", "Ucrânia": "ukraine", "Uruguai": "uruguay",
    "Venezuela": "venezuela", "Vietnã": "vietnam",
}
MODELOS = {"remoto": "Remoto", "hibrido": "Híbrido", "presencial": "Presencial"}
TIPOS_EMPREGO = {"tempo_integral": "Tempo integral (CLT)", "pj": "PJ / contrato", "meio_periodo": "Meio período",
                 "estagio": "Estágio", "temporario": "Temporário"}
SENIORIDADES = {"junior": "Jr", "pleno": "Pl", "senior": "Sr"}
# Moedas que o usuário pode aceitar para vagas fora do país dele (a moeda do país dele sempre vale)
MOEDAS = {"USD": "Dólar (USD)", "EUR": "Euro (EUR)", "GBP": "Libra (GBP)", "CAD": "Dólar canadense (CAD)",
          "CHF": "Franco suíço (CHF)"}
# Moeda de cada país de PAISES, para reconhecer a moeda do país do usuário
MOEDA_DO_PAIS = {
    "África do Sul": "ZAR", "Alemanha": "EUR", "Arábia Saudita": "SAR", "Argentina": "ARS", "Austrália": "AUD",
    "Áustria": "EUR", "Bahrein": "BHD", "Bangladesh": "BDT", "Bélgica": "EUR", "Brasil": "BRL", "Bulgária": "EUR",
    "Canadá": "CAD", "Catar": "QAR", "Chile": "CLP", "China": "CNY", "Chipre": "EUR", "Colômbia": "COP",
    "Coreia do Sul": "KRW", "Costa Rica": "CRC", "Croácia": "EUR", "Dinamarca": "DKK", "Egito": "EGP",
    "Emirados Árabes Unidos": "AED", "Equador": "USD", "Eslováquia": "EUR", "Eslovênia": "EUR", "Espanha": "EUR",
    "Estados Unidos": "USD", "Estônia": "EUR", "Filipinas": "PHP", "Finlândia": "EUR", "França": "EUR",
    "Grécia": "EUR", "Holanda": "EUR", "Hong Kong": "HKD", "Hungria": "HUF", "Índia": "INR", "Indonésia": "IDR",
    "Irlanda": "EUR", "Israel": "ILS", "Itália": "EUR", "Japão": "JPY", "Kuwait": "KWD", "Letônia": "EUR",
    "Lituânia": "EUR", "Luxemburgo": "EUR", "Malásia": "MYR", "Malta": "EUR", "Marrocos": "MAD", "México": "MXN",
    "Nigéria": "NGN", "Noruega": "NOK", "Nova Zelândia": "NZD", "Omã": "OMR", "Panamá": "USD", "Paquistão": "PKR",
    "Peru": "PEN", "Polônia": "PLN", "Portugal": "EUR", "Reino Unido": "GBP", "República Tcheca": "CZK",
    "Romênia": "RON", "Singapura": "SGD", "Suécia": "SEK", "Suíça": "CHF", "Tailândia": "THB", "Taiwan": "TWD",
    "Turquia": "TRY", "Ucrânia": "UAH", "Uruguai": "UYU", "Venezuela": "VES", "Vietnã": "VND",
}
JANELAS = {24: "Últimas 24 horas", 72: "Últimos 3 dias", 168: "Última semana", 360: "Últimos 15 dias",
           720: "Último mês"}
RAIOS_KM = (10, 25, 50, 80)
LEGADOS = ("local", "pais_indeed", "somente_remoto")  # formato antigo do config.json

# Limpeza de vagas antigas (spec 054): grupo -> rótulo; os resultados que o grupo "dispensadas" pode levar
# ("sem_resultado" = vaga encerrada sem resultado escolhido)
GRUPOS_LIMPEZA = {"fora": "Fora dos critérios", "pendente": "Pendentes sem decisão",
                  "dispensadas": "Visitadas e encerradas", "sem_resposta": "Aplicadas sem retorno"}
RESULTADOS_LIMPEZA = ("nao_aprovado", "desisti", "cancelada", "sem_resposta", "sem_resultado")
DIAS_LIMPEZA = 30

# ---------------------------------------------------------------- área internacional e idioma

IDIOMAS = {"pt": "português", "en": "inglês", "es": "espanhol", "fr": "francês", "de": "alemão", "it": "italiano"}
# Regiões (spec 047): nome -> países de PAISES. As marcáveis entram em Regiões aceitas e nos campos de país (países de
# interesse, países para morar, autorização de trabalho); as outras só são reconhecidas no texto da vaga
_AMERICA_NORTE = frozenset({"Estados Unidos", "Canadá", "México"})
_AMERICA_CENTRAL = frozenset({"Costa Rica", "Panamá"})
_AMERICA_SUL = frozenset({"Argentina", "Brasil", "Chile", "Colômbia", "Equador", "Peru", "Uruguai", "Venezuela"})
_UE = frozenset({"Alemanha", "Áustria", "Bélgica", "Bulgária", "Chipre", "Croácia", "Dinamarca", "Eslováquia",
                 "Eslovênia", "Espanha", "Estônia", "Finlândia", "França", "Grécia", "Holanda", "Hungria", "Irlanda",
                 "Itália", "Letônia", "Lituânia", "Luxemburgo", "Malta", "Polônia", "Portugal", "República Tcheca",
                 "Romênia", "Suécia"})
_EUROPA = _UE | {"Reino Unido", "Suíça", "Noruega", "Ucrânia"}
_ORIENTE_MEDIO = frozenset({"Arábia Saudita", "Bahrein", "Catar", "Emirados Árabes Unidos", "Israel", "Kuwait", "Omã",
                            "Turquia"})
_ASIA = _ORIENTE_MEDIO | {"Bangladesh", "China", "Coreia do Sul", "Filipinas", "Hong Kong", "Índia", "Indonésia",
                          "Japão", "Malásia", "Paquistão", "Singapura", "Tailândia", "Taiwan", "Vietnã"}
_OCEANIA = frozenset({"Austrália", "Nova Zelândia"})
_AFRICA = frozenset({"África do Sul", "Egito", "Marrocos", "Nigéria"})
REGIOES_PAISES = {
    "América do Norte": _AMERICA_NORTE, "América Central": _AMERICA_CENTRAL, "América do Sul": _AMERICA_SUL,
    "América Latina": _AMERICA_SUL | _AMERICA_CENTRAL | {"México"},
    "Américas": _AMERICA_NORTE | _AMERICA_CENTRAL | _AMERICA_SUL,
    "União Europeia": _UE, "Europa": _EUROPA, "Ásia": _ASIA, "Oceania": _OCEANIA, "África": _AFRICA,
    # só no texto da vaga
    "Oriente Médio": _ORIENTE_MEDIO, "EMEA": _EUROPA | _ORIENTE_MEDIO | _AFRICA, "Ásia-Pacífico": _ASIA | _OCEANIA,
}
# nome em inglês de cada região marcável: a busca por região (POR_REGIAO) e o nome que a pessoa digita
REGIAO_EN = {"América do Norte": "North America", "América Central": "Central America",
             "América do Sul": "South America", "América Latina": "Latin America", "Américas": "Americas",
             "União Europeia": "European Union", "Europa": "Europe", "Ásia": "Asia", "Oceania": "Oceania",
             "África": "Africa"}
REGIOES_MARCAVEIS = list(REGIAO_EN)
# Regiões aceitas (código -> rótulo): "pais" é o país da pessoa
REGIAO_DO_CODIGO = {"america_norte": "América do Norte", "america_central": "América Central",
                    "america_sul": "América do Sul", "latam": "América Latina", "americas": "Américas",
                    "ue": "União Europeia", "europa": "Europa", "asia": "Ásia", "oceania": "Oceania",
                    "africa": "África"}
REGIOES = {"pais": "Seu país", **REGIAO_DO_CODIGO}
# config de antes da spec 047: "brasil" era o próprio país; "mundo" saiu (vaga do mundo todo sempre passa)
CODIGOS_ANTIGOS = {"brasil": "pais", "mundo": None}
CONTRATACOES = {"contractor": "Contractor (você emite nota)", "eor": "Empregado por EOR (Deel, Remote…)",
                "pj": "PJ no Brasil", "clt": "CLT de empresa com operação no Brasil"}
AREAS = ("nacional", "internacional")
GRUPOS_FORA = ("internacional:", "mudanca:")
# Fontes só do exterior, sem filtro de país (fontes/<nome>.py): rodam numa consulta global por cargo
FONTES_INT = {"remotive": "Remotive", "himalayas": "Himalayas", "remoteok": "RemoteOK", "jobicy": "Jobicy",
              "weworkremotely": "We Work Remotely", "getonboard": "Get on Board"}
GLOBAL = "internacional:global"
# Portais da busca (config.json -> "fontes"), ligados no painel "Filtros da busca"; precisa = o que o portal exige
FONTES_NAC = {"indeed": "Indeed", "gupy": "Gupy", "nerdin": "Nerdin", "infojobs": "InfoJobs", "vagascom": "Vagas.com", "jobbol": "Jobbol",
              "linkedin": "LinkedIn", "startupjobs": "startup.jobs", "jobgether": "JobGether", "fullstack": "FullStack"}
FONTES_PADRAO = ["indeed", "gupy", "nerdin", "infojobs", "vagascom", "jobgether"]
# a EY era portal até a spec 042 (ligada por padrão): quem a tinha passa a tê-la em empresas acompanhadas
EY_EMPRESA = {"sistema": "ey", "id": "ey", "nome": "EY", "url": "https://careers.ey.com/ey/"}
# Portais com login (spec 041), também em "fontes", desligados por padrão; ficam na seção "Portais com login" do painel
FONTES_LOGIN = {"mygreenhouse": "MyGreenhouse Jobs"}
# Portais da lista acima que também rodam na consulta internacional global ("mundo todo"; GLOBAL = True na fonte)
FONTES_GLOBAIS = ("linkedin", "jobgether")
PRECISA = {"startupjobs": "da chave MCP_STARTUP_JOBS no arquivo .env"}
# "Próximos a mapear" no painel (spec 043): portais fora da busca, em estudo ou que não deram (com o motivo). O portal
# que entra na busca sai daqui; o que a pesquisa barra entra como nao_deu (docs/novo-portal.md)
PORTAIS_A_MAPEAR = (
    {"nome": "InHire", "situacao": "em_estudo", "motivo": ""},
    {"nome": "Catho", "situacao": "em_estudo", "motivo": ""},
    {"nome": "Glassdoor", "situacao": "nao_deu",
     "motivo": "Recusou acesso automatizado em 23/10/2026, e a API de parceiros não está aberta."},
)
MAX_EMPRESAS, MAX_FRASES, TAMANHO_FRASE = 50, 30, 120
# palavras comuns que distinguem cada idioma (sem acento); o que aparece em mais de um idioma ficou de fora
PALAVRAS_IDIOMA = {
    "pt": set("nao voce sua seu dos das uma ao mais com na no em vaga empresa conhecimento atividades requisitos "
              "beneficios trabalho nossa nosso sera voces tambem ou pelo pela e um os ter boa bom pessoa nossos nossas "
              "seus suas sao precisa alem incluem vale ser pode ate ja dados vendas saude familia".split()),
    "en": set("the and to of for with you your our we will is are be on this that team experience work skills role "
              "company about have who what".split()),
    "es": set("el los las y con del al sus una trabajo equipo conocimiento puesto buscamos somos tu usted nuestro "
              "nuestra tambien muy".split()),
    "fr": set("le les et des pour avec vous nous dans est sur aux du votre notre poste entreprise travail une".split()),
    "de": set("der die das und mit fur sie wir ist auf ein eine zu im den dem bei als oder unser ihre erfahrung".split()),
    "it": set("il di per che della nel sono nostro nostra esperienza lavoro azienda squadra ruolo gli".split()),
}
MIN_PALAVRAS_IDIOMA = 25
LUGARES = {  # cidades, siglas e regiões que aparecem no local das vagas (sem acento) -> país ou região
    "us": "Estados Unidos", "usa": "Estados Unidos", "u.s.": "Estados Unidos", "united states": "Estados Unidos",
    "eua": "Estados Unidos", "new york": "Estados Unidos", "san francisco": "Estados Unidos",
    "california": "Estados Unidos", "texas": "Estados Unidos", "seattle": "Estados Unidos", "boston": "Estados Unidos",
    "chicago": "Estados Unidos", "austin": "Estados Unidos", "miami": "Estados Unidos", "uk": "Reino Unido",
    "united kingdom": "Reino Unido", "england": "Reino Unido", "london": "Reino Unido", "londres": "Reino Unido",
    "berlin": "Alemanha", "berlim": "Alemanha", "munich": "Alemanha", "paris": "França", "lisbon": "Portugal",
    "lisboa": "Portugal", "amsterdam": "Holanda", "dublin": "Irlanda", "madrid": "Espanha", "barcelona": "Espanha",
    "toronto": "Canadá", "vancouver": "Canadá", "montreal": "Canadá", "buenos aires": "Argentina",
    "santiago": "Chile", "bogota": "Colômbia", "ciudad de mexico": "México", "mexico city": "México",
    "worldwide": "mundo todo", "anywhere": "mundo todo", "global": "mundo todo", "mundo": "mundo todo",
    "europe": "Europa", "europa": "Europa", "emea": "EMEA", "latam": "América Latina",
    "latin america": "América Latina", "america latina": "América Latina", "south america": "América do Sul",
    "america do sul": "América do Sul", "central america": "América Central", "america central": "América Central",
    "americas": "Américas", "brazil": "Brasil", "brasil": "Brasil", "north america": "América do Norte",
    "america do norte": "América do Norte", "eu": "União Europeia", "european union": "União Europeia",
    "uniao europeia": "União Europeia", "anywhere in the world": "mundo todo", "oceania": "Oceania",
    "anz": "Oceania", "asia": "Ásia", "apac": "Ásia-Pacífico", "asia pacific": "Ásia-Pacífico", "africa": "África",
    "middle east": "Oriente Médio", "oriente medio": "Oriente Médio",
}


def pais_do_local(texto) -> str | None:
    """País (em português) ou região que o local da vaga indica; None quando não dá para saber."""
    t = " " + re.sub(r"[^a-z0-9.]+", " ", sem_acento(texto)) + " "
    if not t.strip():
        return None
    nomes = dict(LUGARES)
    for pt, en in PAISES.items():
        nomes.setdefault(sem_acento(pt), pt)
        nomes.setdefault(en, pt)
    achados = []
    for nome, pais in nomes.items():
        m = re.search(r"(?<![a-z0-9])" + re.escape(nome) + r"(?![a-z0-9])", t)
        if m:
            achados.append((m.start(), -len(nome), pais))
    return min(achados)[2] if achados else None


def area_da_vaga(v: dict, f: dict) -> tuple[str, str | None]:
    """(nacional | internacional, país ou região). A área gravada vale; senão, a consulta que achou a vaga
    (internacional só se nenhuma consulta nacional a achou); senão, o local."""
    if v.get("area") in AREAS:
        return v["area"], v.get("pais_vaga")
    grupos = v.get("grupos") or []
    fora = [g.split(":", 1)[1] for g in grupos if g.startswith(GRUPOS_FORA)]
    if fora and len(fora) == len(grupos):
        paises = [x for x in fora if x != "global"]
        if paises and paises[0] in REGIOES_PAISES:
            # consulta por região (spec 047): o país do local, quando diz (o do país da pessoa fica nacional); senão,
            # a região
            pais = pais_do_local(v.get("local"))
            if pais == f["localidade"]["pais"]:
                return "nacional", None
            return "internacional", (pais if pais in PAISES else paises[0])
        if paises:
            return "internacional", paises[0]
        # fonte sem filtro de país: o país ou a região que a vaga exige, quando diz
        return "internacional", (pais_do_local(v.get("restricao_local")) or pais_do_local(v.get("local"))
                                 or "mundo todo")
    if fora:
        return "nacional", None
    pais = pais_do_local(v.get("local"))
    if pais and pais != f["localidade"]["pais"]:
        return "internacional", pais
    return "nacional", None


def idioma_texto(texto) -> str | None:
    """Idioma do texto pelas palavras comuns; None quando o texto é curto ou misturado demais."""
    palavras = re.findall(r"[a-z]+", sem_acento(texto))
    conta = {k: sum(p in lista for p in palavras) for k, lista in PALAVRAS_IDIOMA.items()}
    ordem = sorted(conta.items(), key=lambda x: -x[1])
    (primeiro, n1), (_, n2) = ordem[0], ordem[1]
    if sum(conta.values()) < MIN_PALAVRAS_IDIOMA or n1 < 1.5 * max(n2, 1):
        return None
    return primeiro


def idioma_da_vaga(v: dict) -> str | None:
    """O idioma do portal ou da análise, se houver; senão, o do título e da descrição."""
    for chave in ("idioma", "lang", "language"):
        valor = str(v.get(chave) or "").strip().lower()[:2]
        if re.fullmatch(r"[a-z]{2}", valor):
            return valor
    return idioma_texto(f"{v.get('titulo') or ''} {v.get('descricao') or ''}")


def salario_anual_usd(v: dict) -> float | None:
    """O maior valor anual em dólar que o texto de salário da vaga informa; None quando não dá para saber."""
    texto = sem_acento(re.sub(r"[–—]", " - ", str(v.get("salario") or "")))  # o travessão sumiria e colaria os números
    moeda = str(v.get("moeda") or "").upper()
    if not texto or "r$" in texto or (moeda and moeda != "USD") or not (moeda == "USD" or "usd" in texto or "$" in texto):
        return None
    valores = []
    for m in re.finditer(r"(\d[\d.,]*)\s*(k\b)?", texto):
        bruto = m.group(1).rstrip(".,")
        if re.fullmatch(r"\d{1,3}([.,]\d{3})+", bruto):
            n = float(re.sub(r"[.,]", "", bruto))
        else:
            try:
                n = float(bruto.replace(",", "."))
            except ValueError:
                continue
        valores.append(n * (1000 if m.group(2) else 1))
    if not valores:
        return None
    maior = max(valores)
    if re.search(r"\b(hour|hr|hora|hourly)\b", texto):
        return maior * 2080
    if re.search(r"\b(month|mo|mes|mensal|monthly)\b", texto):
        return maior * 12
    if re.search(r"\b(year|yr|ano|anual|annual|yearly)\b", texto) or maior >= 20000:
        return maior
    return None



def sem_acento(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(s.split())


def pais_pt(nome) -> str | None:
    """Nome do país em português, aceitando também o nome do jobspy (o config antigo usa "Brazil")."""
    alvo = sem_acento(nome)
    for pt, en in PAISES.items():
        if alvo and alvo in (sem_acento(pt), en):
            return pt
    return None


def lugar_pt(nome) -> str | None:
    """País (pais_pt) ou região marcável, pelo nome em português (com ou sem acento) ou em inglês (spec 047)."""
    pais = pais_pt(nome)
    if pais:
        return pais
    alvo = sem_acento(nome)
    for regiao in REGIOES_MARCAVEIS:
        if alvo and alvo in (sem_acento(regiao), sem_acento(REGIAO_EN[regiao])):
            return regiao
    return None


def paises_de(lugar) -> frozenset | None:
    """Os países de um país ou de uma região; None para o mundo todo (todos)."""
    if lugar == "mundo todo":
        return None
    return REGIOES_PAISES.get(lugar) or frozenset({lugar})


def sobrepoe(a, b) -> bool:
    """Os dois lugares (país, região ou mundo todo) têm país em comum."""
    pa, pb = paises_de(a), paises_de(b)
    return pa is None or pb is None or bool(pa & pb)


# ---------------------------------------------------------------- config

def ler_config() -> dict:
    if not CONFIG.exists():
        return {}
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def efetivos(cfg: dict) -> dict:
    """Filtros completos a partir do config.json, aceitando o formato antigo (local, pais_indeed, somente_remoto)."""
    loc = cfg.get("localidade") if isinstance(cfg.get("localidade"), dict) else {}
    pais = pais_pt(loc.get("pais") or cfg.get("pais_indeed") or "Brasil") or "Brasil"
    modelos = cfg.get("modelos")
    if not isinstance(modelos, dict):
        so_remoto = cfg.get("somente_remoto", True)
        modelos = {"remoto": True, "hibrido": not so_remoto, "presencial": not so_remoto}
    inter = cfg.get("internacional") if isinstance(cfg.get("internacional"), dict) else {}
    f = {
        "termos": [str(t) for t in cfg.get("termos") or []],
        "localidade": {"pais": pais, "estado": str(loc.get("estado") or ""), "cidade": str(loc.get("cidade") or ""),
                       "raio_km": int(loc.get("raio_km") or 25)},
        "modelos": {k: bool(modelos.get(k)) for k in MODELOS},
        "internacional": {
            "ativo": bool(inter.get("ativo")),
            "paises": _lugares_cfg(inter.get("paises"), pais),
            "termos": [str(t) for t in inter.get("termos") or []],
            "regioes": _regioes_cfg(inter.get("regioes")),
            "salario_min_anual_usd": _numero(inter.get("salario_min_anual_usd")),
            "fuso_horas": int(_numero(inter.get("fuso_horas"))),
            "contratacao": [c for c in inter.get("contratacao") or [] if c in CONTRATACOES],
            "aceita_mudar": bool(inter.get("aceita_mudar")),
            "paises_mudanca": _lugares_cfg(inter.get("paises_mudanca"), pais),
            "passaporte": bool(inter.get("passaporte")),
            "autorizacao_trabalho": _lugares_cfg(inter.get("autorizacao_trabalho")),
            "precisa_sponsor": bool(inter.get("precisa_sponsor")),
            "fontes": [n for n in FONTES_INT if n in (inter.get("fontes") or [])],
            "frases_restricao": [str(x).strip() for x in inter.get("frases_restricao") or [] if str(x).strip()],
            "frases_positivas": [str(x).strip() for x in inter.get("frases_positivas") or [] if str(x).strip()],
        },
        "idiomas_aceitos": [i for i in cfg.get("idiomas_aceitos") or [] if i in IDIOMAS],
        "janela_horas": int(cfg.get("janela_horas") or 168),
        "tipos_emprego": [t for t in cfg.get("tipos_emprego") or [] if t in TIPOS_EMPREGO],
        "senioridades": [s for s in cfg.get("senioridades") or [] if s in SENIORIDADES],
        "moedas_aceitas": [m for m in cfg.get("moedas_aceitas") or [] if m in MOEDAS],
        "empresas_excluir": [str(e).strip() for e in cfg.get("empresas_excluir") or [] if str(e).strip()],
        "fontes": [str(n) for n in cfg.get("fontes") or FONTES_PADRAO if n != "ey"],
        # empresas acompanhadas, nas duas áreas (spec 031); config antigo: a lista ficava em "internacional"
        "empresas": _com_ey(cfg, [e for e in (cfg["empresas"] if isinstance(cfg.get("empresas"), list)
                                              else inter.get("empresas")) or []
                                  if isinstance(e, dict) and e.get("sistema") and e.get("id")]),
        "limpeza": _limpeza_cfg(cfg.get("limpeza")),
        "limpeza_automatica": _limpeza_automatica_cfg(cfg.get("limpeza_automatica")),
        "agendamento": _agendamento_cfg(cfg.get("agendamento")),
    }
    if not loc and cfg.get("local"):
        f["local_legado"] = str(cfg["local"])  # formato antigo: onde fazer a busca do país
    return f


def _numero(v) -> float:
    try:
        return max(0.0, float(v or 0))
    except (TypeError, ValueError):
        return 0.0


def _lugares_cfg(v, excluir: str | None = None) -> list[str]:
    """Países e regiões de um campo do config.json (nome em português), sem repetir e sem o país da pessoa; o nome
    desconhecido sai (spec 047)."""
    saida = []
    for p in v if isinstance(v, list) else []:
        pp = lugar_pt(p)
        if pp and pp != excluir and pp not in saida:
            saida.append(pp)
    return saida


def _regioes_cfg(v) -> list[str]:
    """Os códigos de Regiões aceitas, com os antigos traduzidos ("brasil" vira "pais"; "mundo" sai), sem repetir."""
    saida = []
    for r in v if isinstance(v, list) else []:
        r = CODIGOS_ANTIGOS.get(r, r) if isinstance(r, str) else None
        if r in REGIOES and r not in saida:
            saida.append(r)
    return saida


def _paises(v, nome: str, excluir: str | None = None) -> list[str]:
    """Países e regiões (spec 047) de um campo do painel; nome desconhecido dá erro."""
    saida = []
    for p in v or []:
        pp = lugar_pt(p)
        if not pp:
            raise ValueError(f"{nome}: país ou região desconhecido: {p}")
        if pp != excluir and pp not in saida:
            saida.append(pp)
    return saida


def _regioes_antigas(v):
    """No que vem do painel, os códigos de antes da spec 047: "brasil" vira "pais" e "mundo" sai, sem erro."""
    if not isinstance(v, list):
        return v
    return [CODIGOS_ANTIGOS.get(r, r) if isinstance(r, str) else r for r in v
            if not (isinstance(r, str) and r in CODIGOS_ANTIGOS and CODIGOS_ANTIGOS[r] is None)]


def _codigos(v, nome: str, validos: dict) -> list[str]:
    if v is None:
        return []
    if not isinstance(v, list) or any(x not in validos for x in v):
        raise ValueError(f"{nome} inválido")
    return [k for k in validos if k in v]


def _textos(v, nome: str, maximo: int, tamanho: int = 80) -> list[str]:
    if v is None:
        return []
    if not isinstance(v, list):
        raise ValueError(f"{nome}: esperava uma lista")
    saida, vistos = [], set()
    for x in v:
        x = str(x).strip()[:tamanho]
        if x and sem_acento(x) not in vistos:
            vistos.add(sem_acento(x))
            saida.append(x)
    if len(saida) > maximo:
        raise ValueError(f"{nome}: no máximo {maximo}")
    return saida


def _com_ey(cfg: dict, empresas: list[dict]) -> list[dict]:
    """Migração da spec 042: a EY ligada nos portais (ou o padrão antigo, sem a chave "fontes" num config com cargos)
    vira empresa acompanhada, uma vez."""
    tinha = "ey" in (cfg["fontes"] if isinstance(cfg.get("fontes"), list) else [])
    tinha = tinha or ("fontes" not in cfg and bool(cfg.get("termos")))
    if not tinha or any(e.get("sistema") == "ey" for e in empresas) or len(empresas) >= MAX_EMPRESAS:
        return empresas
    return [*empresas, dict(EY_EMPRESA)]


def _empresas(v) -> list[dict]:
    """Empresas acompanhadas: o link da página de vagas de cada uma (ou a empresa já reconhecida)."""
    if v is None:
        return []
    if not isinstance(v, list):
        raise ValueError("empresas: esperava uma lista")
    from fontes import ats  # aqui para o filtros.py não depender das fontes ao ser importado

    saida, vistas = [], set()
    for x in v:
        url = str((x.get("url") if isinstance(x, dict) else x) or "").strip()
        if not url:
            continue
        try:  # a empresa já reconhecida pelo botão Adicionar (com o sistema) é conferida sem pedido (spec 042)
            e = ats.conferir(x) if isinstance(x, dict) and x.get("sistema") else ats.reconhecer(url)
        except ValueError as erro:
            raise ValueError(f"empresa {url[:80]}: {erro}") from None
        if isinstance(x, dict) and str(x.get("nome") or "").strip():
            e["nome"] = str(x["nome"]).strip()[:80]
        if (e["sistema"], e["id"].lower()) not in vistas:
            vistas.add((e["sistema"], e["id"].lower()))
            saida.append(e)
    if len(saida) > MAX_EMPRESAS:
        raise ValueError(f"empresas: no máximo {MAX_EMPRESAS}")
    return saida


def _inteiro(v, nome: str, minimo: int, maximo: int) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise ValueError(f"{nome} inválido") from None
    if not minimo <= n <= maximo:
        raise ValueError(f"{nome} deve ficar entre {minimo} e {maximo}")
    return n


def validar(e: dict) -> dict:
    """Valida o que vem do painel do dashboard. Devolve os filtros no formato do config.json."""
    if not isinstance(e, dict):
        raise ValueError("filtros inválidos")
    termos = _textos(e.get("termos"), "cargos", 30)
    if not termos:
        raise ValueError("informe pelo menos um cargo")
    loc = e.get("localidade") if isinstance(e.get("localidade"), dict) else {}
    pais = pais_pt(loc.get("pais"))
    if not pais:
        raise ValueError("escolha um país da lista")
    cidade = str(loc.get("cidade") or "").strip()[:80]
    estado = str(loc.get("estado") or "").strip()[:40]
    raio = _inteiro(loc.get("raio_km") or 25, "raio", 1, 200)
    modelos = e.get("modelos") if isinstance(e.get("modelos"), dict) else {}
    m = {k: bool(modelos.get(k)) for k in MODELOS}
    if not any(m.values()):
        raise ValueError("marque pelo menos um modelo de trabalho")
    if (m["hibrido"] or m["presencial"]) and not cidade:
        raise ValueError("para híbrido ou presencial, informe a cidade")
    inter = e.get("internacional") if isinstance(e.get("internacional"), dict) else {}
    paises_int = _paises(inter.get("paises"), "países de interesse", pais)
    termos_int = _textos(inter.get("termos"), "cargos para o exterior", 10)
    ativo = bool(inter.get("ativo"))  # não depende mais do remoto no país
    fontes_int = _codigos(inter.get("fontes"), "fonte internacional", FONTES_INT)
    # a lista de cima (spec 031); sem ela no pedido (front antigo), a que vinha dentro de "internacional"
    empresas = _empresas(e["empresas"] if "empresas" in e else inter.get("empresas"))
    if ativo and not (paises_int or fontes_int or empresas):
        raise ValueError("escolha pelo menos um país, uma fonte do exterior ou uma empresa para a busca internacional")
    if ativo and not termos_int:
        raise ValueError("informe pelo menos um cargo em inglês para a busca internacional")
    salario = inter.get("salario_min_anual_usd") or 0
    if not isinstance(salario, (int, float)) or isinstance(salario, bool) or not 0 <= salario <= 10_000_000:
        raise ValueError("salário mínimo anual inválido")
    fuso = inter.get("fuso_horas") or 0
    if not isinstance(fuso, int) or isinstance(fuso, bool) or not 0 <= fuso <= 12:
        raise ValueError("as horas de sobreposição de fuso devem ficar entre 0 e 12")
    internacional = {
        "ativo": ativo, "paises": paises_int, "termos": termos_int,
        "regioes": _codigos(_regioes_antigas(inter.get("regioes")), "região", REGIOES),
        "salario_min_anual_usd": salario, "fuso_horas": fuso,
        "contratacao": _codigos(inter.get("contratacao"), "forma de contratação", CONTRATACOES),
        "aceita_mudar": bool(inter.get("aceita_mudar")),
        "paises_mudanca": _paises(inter.get("paises_mudanca"), "países para morar", pais),
        "passaporte": bool(inter.get("passaporte")),
        "autorizacao_trabalho": _paises(inter.get("autorizacao_trabalho"), "autorização de trabalho"),
        "precisa_sponsor": bool(inter.get("precisa_sponsor")),
        "fontes": fontes_int,
        "frases_restricao": _textos(inter.get("frases_restricao"), "frases de restrição", MAX_FRASES, TAMANHO_FRASE),
        "frases_positivas": _textos(inter.get("frases_positivas"), "frases positivas", MAX_FRASES, TAMANHO_FRASE),
    }
    tipos = e.get("tipos_emprego") or []
    sen = e.get("senioridades") or []
    if not isinstance(tipos, list) or any(t not in TIPOS_EMPREGO for t in tipos):
        raise ValueError("tipo de emprego inválido")
    if not isinstance(sen, list) or any(s not in SENIORIDADES for s in sen):
        raise ValueError("senioridade inválida")
    moedas = e.get("moedas_aceitas") or []
    if not isinstance(moedas, list) or any(m not in MOEDAS for m in moedas):
        raise ValueError("moeda inválida")
    portais = {}
    if "fontes" in e:  # só quando o painel manda: quem não manda mantém a lista do config.json
        lista = e.get("fontes") if isinstance(e.get("fontes"), list) else []
        fontes = [k for k in FONTES_NAC if k in lista]  # nome desconhecido (de um config antigo) é ignorado
        if not fontes:  # um portal com login sozinho não basta: ele não roda na busca pelo terminal
            raise ValueError("marque pelo menos um portal")
        portais["fontes"] = fontes + [k for k in FONTES_LOGIN if k in lista]
    # "agendamento" (spec 064) e "limpeza_automatica" (spec 066) também: só a própria aba grava
    # "limpeza" (spec 054) é ignorada aqui: o painel devolve o objeto lido ao abrir, e só a aba Limpeza
    # (PUT /api/limpeza, salvar_limpeza) grava os critérios; assim o Salvar filtros não desfaz o que a aba gravou
    return {**portais,
        "termos": termos,
        "localidade": {"pais": pais, "estado": estado, "cidade": cidade, "raio_km": raio},
        "modelos": m,
        "internacional": internacional,
        "empresas": empresas,
        "idiomas_aceitos": _codigos(e.get("idiomas_aceitos"), "idioma", IDIOMAS),
        "janela_horas": _inteiro(e.get("janela_horas") or 168, "período de publicação", 1, 720),
        "tipos_emprego": [t for t in TIPOS_EMPREGO if t in tipos],
        "senioridades": [s for s in SENIORIDADES if s in sen],
        "moedas_aceitas": [m for m in MOEDAS if m in moedas],
        "empresas_excluir": _textos(e.get("empresas_excluir"), "empresas a excluir", 100),
    }


def salvar(entrada: dict) -> dict:
    """Grava os filtros no config.json, mantendo as outras chaves (perfil, fontes, titulo_excluir…)."""
    novos = validar(entrada)
    cfg = ler_config()
    if not cfg.get("termos") and EXEMPLO.exists():  # ainda sem filtros (talvez só com "ia"): parte do exemplo
        cfg = {**json.loads(EXEMPLO.read_text(encoding="utf-8")), **cfg}
    for k in LEGADOS:
        cfg.pop(k, None)
    if "fontes" not in novos and "empresas" in novos:  # a EY migrada já veio na lista de empresas (spec 042)
        cfg["fontes"] = [n for n in (cfg.get("fontes") or FONTES_PADRAO) if n != "ey"]
    cfg.update(novos)
    _gravar(cfg)
    return efetivos(cfg)


# ---------------------------------------------------------------- limpeza de vagas antigas (spec 054)

def limpeza_padrao() -> dict:
    """Os critérios de quem ainda não mexeu na aba Limpeza: os quatro grupos ligados, 30 dias."""
    return {
        "fora": {"ligado": True, "dias": DIAS_LIMPEZA},
        "pendente": {"ligado": True, "dias": DIAS_LIMPEZA, "nota_abaixo_de": None},
        "dispensadas": {"ligado": True, "dias": DIAS_LIMPEZA, "resultados": list(RESULTADOS_LIMPEZA)},
        "sem_resposta": {"ligado": True, "dias": DIAS_LIMPEZA},
    }


def _inteiro_ou_nada(v, minimo: int, maximo: int) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) and minimo <= v <= maximo else None


def _limpeza_cfg(v) -> dict:
    """Os critérios do config.json completados com os padrões; o que estiver fora do formato fica no padrão."""
    saida = limpeza_padrao()
    if not isinstance(v, dict):
        return saida
    for grupo, crit in saida.items():
        c = v.get(grupo)
        if not isinstance(c, dict):
            continue
        if isinstance(c.get("ligado"), bool):
            crit["ligado"] = c["ligado"]
        crit["dias"] = _inteiro_ou_nada(c.get("dias"), 1, 365) or crit["dias"]
        if grupo == "pendente":
            crit["nota_abaixo_de"] = _inteiro_ou_nada(c.get("nota_abaixo_de"), 1, 100)
        if grupo == "dispensadas" and isinstance(c.get("resultados"), list):
            crit["resultados"] = [r for r in RESULTADOS_LIMPEZA if r in c["resultados"]]
    return saida


def validar_limpeza(e) -> dict:
    """Valida os critérios que vêm da aba Limpeza. Grupo ausente fica no padrão; valor inválido é erro."""
    if not isinstance(e, dict):
        raise ValueError("critérios da limpeza inválidos")
    saida = limpeza_padrao()
    for grupo, crit in saida.items():
        c = e.get(grupo)
        if c is None:
            continue
        if not isinstance(c, dict):
            raise ValueError(f"critérios de {GRUPOS_LIMPEZA[grupo]} inválidos")
        crit["ligado"] = bool(c.get("ligado", True))
        crit["dias"] = _inteiro(c.get("dias", DIAS_LIMPEZA), f"prazo de {GRUPOS_LIMPEZA[grupo]}", 1, 365)
        if grupo == "pendente":
            nota = c.get("nota_abaixo_de")
            crit["nota_abaixo_de"] = None if nota in (None, "") else _inteiro(nota, "nota máxima das pendentes", 1, 100)
        if grupo == "dispensadas" and "resultados" in c:
            crit["resultados"] = _codigos(c["resultados"], "resultado da limpeza", dict.fromkeys(RESULTADOS_LIMPEZA))
    return saida


def salvar_limpeza(entrada) -> dict:
    """Grava só os critérios da limpeza no config.json (a aba Limpeza não depende dos outros filtros)."""
    novos = validar_limpeza(entrada)
    cfg = ler_config()
    cfg["limpeza"] = novos
    _gravar(cfg)
    return novos


# ---------------------------------------------------------------- limpeza automática (spec 066)

DIAS_LIMPEZA_AUTOMATICA = 15


def limpeza_automatica_padrao() -> dict:
    """Limpeza automática (spec 066): desligada; `dias` é a idade a partir da qual a vaga fora do funil sai."""
    return {"ligada": False, "dias": DIAS_LIMPEZA_AUTOMATICA}


def _limpeza_automatica_cfg(v) -> dict:
    """A limpeza automática do config.json completada com o padrão; fora do formato fica no padrão."""
    saida = limpeza_automatica_padrao()
    if not isinstance(v, dict):
        return saida
    if isinstance(v.get("ligada"), bool):
        saida["ligada"] = v["ligada"]
    saida["dias"] = _inteiro_ou_nada(v.get("dias"), 1, 365) or saida["dias"]
    return saida


def validar_limpeza_automatica(entrada, atual: dict | None = None) -> dict:
    """Valida sem gravar. Campo ausente fica como está; valor inválido dá erro."""
    if not isinstance(entrada, dict):
        raise ValueError("limpeza automática inválida")
    novos = dict(atual or limpeza_automatica_padrao())
    if "ligada" in entrada:
        novos["ligada"] = bool(entrada["ligada"])
    if "dias" in entrada:
        d = None if isinstance(entrada["dias"], bool) else entrada["dias"]
        novos["dias"] = _inteiro(d, "idade das vagas na limpeza automática", 1, 365)
    return novos


def salvar_limpeza_automatica(entrada) -> dict:
    """Grava só a limpeza automática no config.json."""
    cfg = ler_config()
    novos = validar_limpeza_automatica(entrada, _limpeza_automatica_cfg(cfg.get("limpeza_automatica")))
    cfg["limpeza_automatica"] = novos
    _gravar(cfg)
    return novos


# ---------------------------------------------------------------- busca agendada (spec 064)

HORARIO_PADRAO = "08:00"
_RE_HORARIO = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def agendamento_padrao() -> dict:
    """Quem ainda não mexeu na aba Agendamento: desligado, 08:00, sem "Continuar de onde parou" nem completar."""
    return {"ligado": False, "horario": HORARIO_PADRAO, "continuar": False, "completar": False}


def _horario(v) -> str | None:
    s = str(v or "").strip()
    if re.fullmatch(r"\d:\d\d", s):
        s = "0" + s
    return s if _RE_HORARIO.match(s) else None


def _agendamento_cfg(v) -> dict:
    """O agendamento do config.json completado com o padrão; o que estiver fora do formato fica no padrão."""
    saida = agendamento_padrao()
    if not isinstance(v, dict):
        return saida
    for k in ("ligado", "continuar", "completar"):
        if isinstance(v.get(k), bool):
            saida[k] = v[k]
    saida["horario"] = _horario(v.get("horario")) or saida["horario"]
    return saida


def validar_agendamento(e, atual: dict | None = None) -> dict:
    """Valida o que vem da aba Agendamento (ou do terminal). Campo ausente fica como está; horário inválido é erro."""
    if not isinstance(e, dict):
        raise ValueError("agendamento inválido")
    saida = dict(atual or agendamento_padrao())
    for k in ("ligado", "continuar", "completar"):
        if k in e:
            saida[k] = bool(e[k])
    if "horario" in e:
        h = _horario(e["horario"])
        if not h:
            raise ValueError("horário inválido: use HH:MM")
        saida["horario"] = h
    return saida


def salvar_agendamento(entrada) -> dict:
    """Grava só o agendamento no config.json (a aba Agendamento não depende dos outros filtros)."""
    cfg = ler_config()
    novos = validar_agendamento(entrada, _agendamento_cfg(cfg.get("agendamento")))
    cfg["agendamento"] = novos
    _gravar(cfg)
    return novos


def _gravar(cfg: dict) -> None:
    tmp = CONFIG.with_name(CONFIG.name + ".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + chr(10), encoding="utf-8")
    os.replace(tmp, CONFIG)


def empresa_igual(lista: list[dict], e: dict) -> dict | None:
    """A empresa da lista com o mesmo sistema e o mesmo nome no sistema (sem diferença de maiúsculas)."""
    return next((x for x in lista if x.get("sistema") == e.get("sistema")
                 and str(x.get("id") or "").lower() == str(e.get("id") or "").lower()), None)


def acompanhar(url: str) -> tuple[dict, bool, list[dict]]:
    """Põe uma empresa na lista de empresas acompanhadas pelo link (página de vagas ou vaga), a pedido da pessoa, sem
    revalidar os outros filtros (spec 031). Domínio desconhecido: um pedido à página para descobrir o sistema (spec
    042). Devolve (empresa, nova, empresas); ValueError com a mensagem para a pessoa (link não reconhecido, portal de
    vagas, lista cheia)."""
    from fontes import ats  # aqui para o filtros.py não depender das fontes ao ser importado

    e = ats.descobrir(str(url or "").strip()[:1000])
    cfg = ler_config()
    empresas = efetivos(cfg)["empresas"]
    igual = empresa_igual(empresas, e)
    if igual:
        return igual, False, empresas
    if len(empresas) >= MAX_EMPRESAS:
        raise ValueError(f"a lista de empresas está cheia ({MAX_EMPRESAS}); remova uma no painel Filtros da busca")
    empresas = [*empresas, e]
    cfg["empresas"] = empresas  # no nível de cima; a lista antiga, dentro de "internacional", sai
    if isinstance(cfg.get("internacional"), dict):
        cfg["internacional"].pop("empresas", None)
    if isinstance(cfg.get("fontes"), list) and "ey" in cfg["fontes"]:  # a EY já migrou para a lista (spec 042)
        cfg["fontes"] = [n for n in cfg["fontes"] if n != "ey"]
    _gravar(cfg)
    return e, True, empresas


def opcoes() -> dict:
    """Listas que o painel do dashboard mostra."""
    from fontes import FONTES

    return {"paises": sorted(PAISES, key=sem_acento), "modelos": MODELOS, "tipos_emprego": TIPOS_EMPREGO,
            "senioridades": SENIORIDADES, "moedas": MOEDAS, "moeda_do_pais": MOEDA_DO_PAIS,
            "janelas": JANELAS, "raios_km": RAIOS_KM, "idiomas": IDIOMAS, "regioes": REGIOES,
            # spec 047: as regiões dos campos de país e os portais que procuram por região
            "regioes_lugar": list(REGIOES_MARCAVEIS),
            "fontes_regiao": [n for n, fonte in FONTES.items() if getattr(fonte, "POR_REGIAO", False)],
            "contratacao": CONTRATACOES, "fontes_int": fontes_int(), "fontes_nac": fontes_nac(),
            "fontes_login": fontes_login(), "portais_a_mapear": [dict(p) for p in PORTAIS_A_MAPEAR]}


def fontes_nac() -> list[dict]:
    """Os portais da busca para o painel: nome, rótulo, termos de uso e o que cada um precisa."""
    from fontes import FONTES

    return [{"nome": n, "rotulo": r, "termos": getattr(FONTES.get(n), "TERMOS", ""), "precisa": PRECISA.get(n, "")}
            for n, r in FONTES_NAC.items() if n in FONTES]


def fontes_login() -> list[dict]:
    """Os portais com login para o painel (spec 041): nome, rótulo, termos, o aviso de risco que a pessoa confirma ao
    ligar e o aviso do login."""
    from fontes import FONTES

    return [{"nome": n, "rotulo": r, "termos": getattr(FONTES[n], "TERMOS", ""),
             "aviso_risco": getattr(FONTES[n], "AVISO_RISCO", ""), "aviso_login": getattr(FONTES[n], "AVISO_LOGIN", "")}
            for n, r in FONTES_LOGIN.items() if n in FONTES]


def fontes_int() -> list[dict]:
    """As fontes do exterior para o painel: nome, rótulo e o resumo dos termos de uso de cada uma."""
    from fontes import FONTES

    return [{"nome": n, "rotulo": r, "termos": getattr(FONTES.get(n), "TERMOS", "")} for n, r in FONTES_INT.items()
            if n in FONTES]


def criterios_extra(f: dict) -> list[str]:
    """Critérios além de local e modelo, em texto, para o digest da busca e para a análise automática."""
    crit = []
    if f["senioridades"]:
        crit.append("senioridade " + "/".join(SENIORIDADES[s] for s in f["senioridades"]))
    if f["tipos_emprego"]:
        crit.append("tipo de emprego " + ", ".join(TIPOS_EMPREGO[t] for t in f["tipos_emprego"]))
    if f["moedas_aceitas"]:
        local = MOEDA_DO_PAIS.get(f["localidade"]["pais"])
        crit.append(f"fora do país ({local or 'moeda local'} sempre vale), salário só em " + ", ".join(f["moedas_aceitas"]))
    if f["idiomas_aceitos"]:
        crit.append("vaga só em " + _lista_e([IDIOMAS[i] for i in f["idiomas_aceitos"]]))
    inter = f["internacional"]
    if inter["ativo"]:
        partes = []
        if inter["regioes"]:
            partes.append("regiões aceitas: " + ", ".join(regioes_aceitas(f)))
        if inter["contratacao"]:
            partes.append("contratação aceita: " + ", ".join(CONTRATACOES[c] for c in inter["contratacao"]))
        if inter["fuso_horas"]:
            partes.append(f"pelo menos {inter['fuso_horas']} h de sobreposição de fuso com o Brasil")
        if inter["salario_min_anual_usd"]:
            partes.append(f"salário mínimo de US$ {inter['salario_min_anual_usd']:,.0f} por ano")
        partes.append("passaporte válido: " + ("sim" if inter["passaporte"] else "não"))
        partes.append("autorização de trabalho em: " + (", ".join(inter["autorizacao_trabalho"]) or "nenhum país"))
        partes.append("precisa de patrocínio de visto: " + ("sim" if inter["precisa_sponsor"] else "não"))
        if inter["aceita_mudar"]:
            partes.append("aceita morar fora" + (" (" + ", ".join(inter["paises_mudanca"]) + ")" if inter["paises_mudanca"] else ""))
        crit.append("vagas internacionais: " + "; ".join(partes))
    return crit


def _lista_e(itens: list[str]) -> str:
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]


# ---------------------------------------------------------------- consultas

def cidade_rotulo(f: dict) -> str:
    loc = f["localidade"]
    return ", ".join(x for x in (loc["cidade"], loc["estado"]) if x)


def _onde(lugar: str) -> dict:
    """O lugar de uma consulta do exterior: o país (nome do jobspy) ou, para uma região (spec 047), "regiao" com o
    nome em inglês e país nenhum; só os portais com POR_REGIAO atendem a consulta por região."""
    if lugar in REGIAO_EN:
        return {"pais": None, "pais_nome": lugar, "regiao": REGIAO_EN[lugar]}
    return {"pais": PAISES[lugar], "pais_nome": lugar}


def consultas(f: dict, incluir_presencial: bool = False) -> list[dict]:
    """Uma consulta por termo em cada grupo: remoto no país, cidade (híbrido/presencial) e cada país do exterior."""
    m, loc, inter = f["modelos"], f["localidade"], f["internacional"]
    pais = PAISES[loc["pais"]]
    cidade = cidade_rotulo(f) if loc["cidade"] else ""
    # sem cidade, híbrido/presencial só dá para buscar no país inteiro, sem o filtro de remoto (como no formato antigo)
    pais_sem_filtro = incluir_presencial or ((m["hibrido"] or m["presencial"]) and not cidade)
    lista = []
    if m["remoto"] or pais_sem_filtro:
        for t in f["termos"]:
            lista.append({"grupo": "pais" if pais_sem_filtro else "remoto", "termo": t, "pais": pais,
                          "pais_nome": loc["pais"], "local": f.get("local_legado"), "raio_km": None,
                          "remoto": not pais_sem_filtro, "area": "nacional",
                          "modelos": [k for k in MODELOS if m[k] or incluir_presencial] if pais_sem_filtro else ["remoto"],
                          "tipos_emprego": f.get("tipos_emprego", []), "empresas": f.get("empresas") or []})
    if cidade and (m["hibrido"] or m["presencial"]):
        for t in f["termos"]:
            lista.append({"grupo": "local", "termo": t, "pais": pais, "pais_nome": loc["pais"], "local": cidade,
                          "cidade": loc["cidade"], "estado": loc["estado"], "raio_km": loc["raio_km"],
                          "remoto": False, "area": "nacional", "modelos": [k for k in ("presencial", "hibrido") if m[k]],
                          "tipos_emprego": f.get("tipos_emprego", []), "empresas": f.get("empresas") or []})
    if inter["ativo"]:  # não depende do remoto no país
        for p in inter["paises"]:
            for t in inter["termos"] or f["termos"]:
                lista.append({"grupo": f"internacional:{p}", "termo": t, **_onde(p),
                              "local": None, "raio_km": None, "remoto": True, "area": "internacional",
                              "modelos": ["remoto"], "tipos_emprego": f.get("tipos_emprego", [])})
        if inter.get("aceita_mudar"):  # presencial e híbrido nos países para onde aceita se mudar
            for p in inter.get("paises_mudanca") or inter["paises"]:
                for t in inter["termos"] or f["termos"]:
                    lista.append({"grupo": f"mudanca:{p}", "termo": t, **_onde(p),
                                  "local": None, "raio_km": None, "remoto": False, "area": "internacional",
                                  "modelos": ["presencial", "hibrido"], "tipos_emprego": f.get("tipos_emprego", [])})
        if inter.get("fontes") or f.get("empresas") or any(n in FONTES_GLOBAIS for n in f.get("fontes", [])):
            # uma consulta por cargo
            for t in inter["termos"] or f["termos"]:
                lista.append({"grupo": GLOBAL, "termo": t, "pais": None, "pais_nome": None, "local": None,
                              "raio_km": None, "remoto": not inter.get("aceita_mudar"), "area": "internacional",
                              "global": True, "empresas": f.get("empresas") or [],
                              "modelos": list(MODELOS) if inter.get("aceita_mudar") else ["remoto"],
                              "tipos_emprego": f.get("tipos_emprego", [])})
    return lista


MAX_EXPRESSAO = 200  # caracteres da consulta combinada (cargos ligados por OR)


def _forma_or(termo: str) -> str:
    """O cargo como entra na expressão: entre aspas fica igual; de várias palavras sem aspas vai entre parênteses
    (para o OR não separar as palavras); aspas soltas saem."""
    t = " ".join(str(termo).split())
    if len(t) > 2 and t[0] == '"' and t[-1] == '"' and t.count('"') == 2:
        return t
    t = t.replace('"', "").strip()
    return f"({t})" if " " in t else t


def expressao_or(termos: list[str], maximo: int = MAX_EXPRESSAO) -> list[tuple[list[str], str]]:
    """Os cargos ligados por OR, em partes de até `maximo` caracteres, na ordem da configuração:
    [(cargos da parte, expressão)]. Com um cargo só na parte, a expressão é o próprio cargo."""
    partes: list[tuple[list[str], list[str]]] = []
    for t in termos:
        forma = _forma_or(t)
        if not forma.strip('"()'):
            continue
        if partes and len(" OR ".join(partes[-1][1] + [forma])) <= maximo:
            partes[-1][0].append(t)
            partes[-1][1].append(forma)
        else:
            partes.append(([t], [forma]))
    return [(ts, ts[0] if len(ts) == 1 else " OR ".join(fs)) for ts, fs in partes]


def termos_no_titulo(titulo: str, termos: list[str]) -> list[str]:
    """Os cargos que aparecem no título (sem acento, sem diferenciar maiúsculas): todas as palavras; entre aspas,
    em sequência."""
    tn = " " + " ".join(re.findall(r"\w+", sem_acento(titulo))) + " "
    achados = []
    for t in termos:
        palavras = re.findall(r"\w+", sem_acento(t))
        if not palavras:
            continue
        if str(t).strip().startswith('"'):
            ok = " " + " ".join(palavras) + " " in tn
        else:
            ok = all(f" {p} " in tn for p in palavras)
        if ok:
            achados.append(t)
    return achados


MAX_CARGOS_AVISO = 5
FONTES_LIMITADAS = ("linkedin", "indeed")  # portais que bloqueiam com muitas consultas


def aviso_cargos(f: dict, fontes: list[str]) -> str | None:
    """Aviso (não bloqueia) quando há mais de 5 cargos e um portal que bloqueia com muitas consultas está ligado."""
    if not any(n in FONTES_LIMITADAS for n in fontes):
        return None
    inter = f.get("internacional") or {}
    exterior = len(inter.get("termos") or []) if inter.get("ativo") else 0
    if max(len(f.get("termos") or []), exterior) > MAX_CARGOS_AVISO:
        return (f"Mais de {MAX_CARGOS_AVISO} cargos com LinkedIn ou Indeed ligados aumentam o risco de bloqueio desses "
                "portais.")
    return None


def resumo(f: dict) -> str:
    m, loc = f["modelos"], f["localidade"]
    partes = []
    if m["remoto"]:
        partes.append(f"remoto ({loc['pais']})")
    locais = [MODELOS[k].lower() for k in ("hibrido", "presencial") if m[k]]
    if locais:
        onde = f"em {cidade_rotulo(f)} ({loc['raio_km']} km)" if loc["cidade"] else f"em {loc['pais']}"
        partes.append(f"{' e '.join(locais)} {onde}")
    inter = f["internacional"]
    if inter["ativo"]:
        if inter["paises"]:
            partes.append(f"remoto no exterior: {', '.join(inter['paises'])}")
        if inter.get("aceita_mudar") and (inter.get("paises_mudanca") or inter["paises"]):
            partes.append(f"presencial ou híbrido em: {', '.join(inter.get('paises_mudanca') or inter['paises'])}")
        if inter.get("fontes"):
            partes.append("fontes do exterior: " + ", ".join(FONTES_INT[n] for n in inter["fontes"]))
    if f.get("empresas"):  # nas duas áreas (spec 031)
        n = len(f["empresas"])
        partes.append(f"{n} empresa{'s' if n > 1 else ''} acompanhada{'s' if n > 1 else ''}")
    return "; ".join(partes)


# ---------------------------------------------------------------- elegibilidade (vagas do exterior)

# Países de cada região que o anúncio pode exigir ("mundo todo" vale para qualquer país): o catálogo da spec 047
PAISES_DA_REGIAO = REGIOES_PAISES
# Frases padrão do anúncio (sem acento, minúsculas); a pessoa amplia com frases_restricao e frases_positivas
NAO_PATROCINA = (
    r"(do|does|will|can|are|is) not (currently )?(offer|provide|support)( any)?( work)?( visa)? sponsorship",
    r"(do|does|will|can|are|is) not (currently |be able to )?sponsor",
    r"(cannot|can't|won't|unable to|not able to) (offer |provide |support )?(visa |work visa )?sponsor",
    r"no (visa |work visa |immigration )?sponsorship", r"without (the need for )?(visa |current or future )?sponsorship",
    r"sponsorship (is )?not (available|offered|provided|possible)", r"not eligible for (visa )?sponsorship",
    r"nao (oferecemos|patrocinamos) (o )?(patrocinio de )?visto",
)
PATROCINA = (
    r"visa sponsorship (is )?(available|offered|provided|possible)",
    r"(we|will|can|happy to) (also )?sponsor (your |work |a )?visa",
    r"(offer|offers|provide|provides|including|includes) (full )?(visa )?sponsorship", r"sponsorship (is )?available",
    r"will sponsor", r"patrocinio de visto",
)
RELOCATION = (
    r"relocation (package|assistance|support|bonus|budget|allowance|is offered|is available|is provided|offered|available|provided)",
    r"(offer|offers|provide|provides|including|includes) relocation", r"help (you )?relocate", r"ajuda (de|com a) mudanca",
)
_LUGAR = (r"(?P<lugar>[a-z][a-z .&']{1,40}?)(?=$|[,;:()!?/]|\. | (and|or|with|without|for|who|to|at|as|is|are|if|by"
          r"|on|including)\b)")
EXIGE_LUGAR = (  # o grupo "lugar" é o país ou a região que o anúncio exige
    r"(authori[sz]ed|eligible|permitted|legally able|able) to work (legally |permanently )?(in|for) (the )?" + _LUGAR,
    r"(right|authori[sz]ation|permit) to work (in|for) (the )?" + _LUGAR,
    r"(must|need to|required to|should) (currently )?(reside|live|be based|be located|be living|be a (legal )?resident)"
    r" (in|within) (the )?" + _LUGAR,
    r"(only|exclusively) (open to|accepting|considering|hiring) (candidates|applicants|residents|people|talent)? ?"
    r"(based |located |residing |living )?(in|from|within) (the )?" + _LUGAR,
    r"(open|available) (only )?to (candidates|applicants|residents|people|talent) (based |located |residing |living )?"
    r"(in|from|within) (the )?" + _LUGAR,
    r"(?P<lugar>\b(?:[a-z.]+ ){0,2}[a-z.]+) (citizens?|residents?|based candidates|applicants) only\b",
    r"(?P<lugar>\b(?:[a-z.]+ ){0,1}[a-z.]+) only\b",
    r"\bonly (in|from|within) (the )?" + _LUGAR,
    r"must be an? (?P<lugar>[a-z.]+(?: [a-z.]+)?) citizen",
)
SINAL_PATROCINIO, SINAL_RELOCATION = "Oferece patrocínio de visto", "Oferece relocation"


def _inclui(lugar: str, pais: str) -> bool:
    """O lugar exigido (país ou região) tem país em comum com o lugar da pessoa (país ou região, spec 047)."""
    return sobrepoe(lugar, pais)


def regioes_aceitas(f: dict) -> list[str]:
    """As regiões aceitas da pessoa como lugares (nomes do catálogo); "pais" é o país dela."""
    casa = f["localidade"]["pais"]
    return [casa if r == "pais" else REGIAO_DO_CODIGO[r] for r in f["internacional"].get("regioes") or []
            if r == "pais" or r in REGIAO_DO_CODIGO]


def _lugares(texto) -> list[str]:
    """Países e regiões que um texto de restrição de local cita ("USA, Canada", "Remote, France", "Worldwide")."""
    achados = []
    for parte in re.split(r"[;,/|()]| or | and ", sem_acento(texto)):
        lugar = pais_do_local(parte)
        if lugar and lugar not in achados:
            achados.append(lugar)
    return achados


def aberta_ao_pais(texto, pais: str) -> bool:
    """O local da vaga cita o país, uma região que o inclui ou o mundo todo ("Remote, Brazil", "Latin America",
    "Anywhere"). "Remote" sozinho não cita lugar e não conta (empresas acompanhadas na busca nacional, spec 031)."""
    return any(_inclui(lugar, pais) for lugar in _lugares(texto))


def so_regioes(texto) -> bool:
    """O local cita lugares, e todos são regiões ou o mundo todo ("Latin America", "Anywhere"): vaga remota mesmo sem a
    palavra "Remote" (Greenhouse, spec 031)."""
    lugares = _lugares(texto)
    return bool(lugares) and all(lugar == "mundo todo" or lugar in PAISES_DA_REGIAO for lugar in lugares)


def _acha(padroes, texto: str) -> bool:
    return any(re.search(p, texto) for p in padroes)


def _lista_ou(itens: list[str]) -> str:
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " ou " + itens[-1]


def elegibilidade(v: dict, f: dict) -> dict:
    """Cortes e sinais de uma vaga do exterior, sem IA, pelo campo de restrição do portal e pelas frases do
    anúncio, contra as caixas da pessoa. Devolve {"motivos": [...], "sinais": [...]}; o ambíguo passa."""
    inter, casa = f["internacional"], f["localidade"]["pais"]
    corpo = sem_acento(f"{v.get('titulo') or ''}. {v.get('descricao') or ''}")
    sinais = []
    nao_patrocina = _acha(NAO_PATROCINA, corpo)
    patrocina = not nao_patrocina and _acha(PATROCINA, corpo)
    if patrocina:
        sinais.append(SINAL_PATROCINIO)
    if _acha(RELOCATION, corpo):
        sinais.append(SINAL_RELOCATION)
    for frase in inter.get("frases_positivas") or []:
        if sem_acento(frase) and sem_acento(frase) in corpo and frase not in sinais:
            sinais.append(frase)
    motivos = []
    if area_da_vaga(v, f)[0] != "internacional":
        return {"motivos": motivos, "sinais": sinais}
    pode = [casa, *inter.get("autorizacao_trabalho", [])]  # onde a pessoa pode trabalhar hoje
    serve = lambda lugares: any(_inclui(lugar, p) for lugar in lugares for p in pode)
    # 1 e 2: país ou região exigidos (campo do portal e frases), sem autorização e sem patrocínio
    restricao = v.get("restricao_local")
    do_campo = _lugares(restricao)
    das_frases, trecho = [], ""
    for padrao in EXIGE_LUGAR:
        for m in re.finditer(padrao, corpo):
            lugar = pais_do_local(m.group("lugar"))
            if lugar and lugar not in das_frases:
                das_frases.append(lugar)
                trecho = trecho or m.group(0).strip()
    for lugares, fonte in ((do_campo, restricao), (das_frases, trecho)):
        if lugares and not serve(lugares) and not patrocina:
            onde = _lista_ou(lugares)
            if nao_patrocina and inter.get("precisa_sponsor"):
                motivos.append(f"Exige autorização de trabalho em: {onde}; não patrocina visto")
            else:
                motivos.append(f"Só aceita quem está em: {onde} (o anúncio diz “{str(fonte)[:80]}”)")
            break
    # 3: regiões aceitas pela pessoa, por sobreposição (spec 047): passa a vaga aberta a um lugar com país em comum com
    # alguma região marcada; a aberta ao mundo todo e a que não diz o lugar sempre passam
    aceitas = regioes_aceitas(f)
    lugares = do_campo or das_frases
    if (not motivos and aceitas and lugares and "mundo todo" not in lugares
            and not any(sobrepoe(lugar, a) for lugar in lugares for a in aceitas)):
        motivos.append(f"Vaga aberta a: {_lista_ou(lugares)}; você aceita {_lista_e(aceitas)}")
    # 4: presencial ou híbrido no exterior
    modelo = v.get("modelo_trabalho")
    if modelo not in MODELOS and (GLOBAL in (v.get("grupos") or []) or v.get("ats")):
        modelo = "presencial" if v.get("remoto") is False else None  # fonte que informa o modelo
    if modelo in ("hibrido", "presencial"):
        pais = area_da_vaga(v, f)[1]
        onde = f" em {v['local']}" if v.get("local") else ""
        if not inter.get("aceita_mudar"):
            motivos.append(f"{MODELOS[modelo]}{onde}; você não marcou que aceita morar fora")
        elif inter.get("paises_mudanca") and pais and not any(sobrepoe(pais, p) for p in inter["paises_mudanca"]):
            motivos.append(f"{MODELOS[modelo]}{onde}; você aceita morar em " + _lista_e(inter["paises_mudanca"]))
    # 5: frases da pessoa
    for frase in inter.get("frases_restricao") or []:
        if sem_acento(frase) and sem_acento(frase) in corpo:
            motivos.append(f"O anúncio diz “{frase}” (frase da sua lista)")
            break
    return {"motivos": motivos, "sinais": sinais}


def sinais(v: dict, f: dict) -> list[str]:
    """Sinais positivos para gravar na vaga (patrocínio, relocation, frases da pessoa)."""
    return elegibilidade(v, f)["sinais"]


# ---------------------------------------------------------------- critérios

def senioridade_titulo(titulo) -> list[str]:
    """Níveis que o título declara (mesma regra do dashboard): Jr, Pl, Sr, Snr, Mid-level, Semi Senior…"""
    t = " " + " ".join(re.sub("[^a-z0-9]+", " ", sem_acento(titulo)).split()) + " "
    t = re.sub(" semi ?(senior|sr) ", " ssr ", t)  # "Semi Senior" (espanhol) é pleno
    niveis = []
    if re.search(" (jr|junior|entry level) ", t):
        niveis.append("junior")
    if re.search(" (pl(?! sql )|pleno|mid|intermediate|intermediario|intermediaria|ssr|ii) ", t):
        niveis.append("pleno")
    if re.search(" (sr|snr|senior|iii|principal) ", t):
        niveis.append("senior")
    return niveis


def na_cidade(v: dict, f: dict) -> bool:
    cidade = sem_acento(f["localidade"]["cidade"])
    if not cidade:
        return True  # sem cidade configurada, vale em qualquer lugar (formato antigo)
    return "local" in (v.get("grupos") or []) or cidade in sem_acento(v.get("local"))


def empresa_excluida(empresa, excluir: list[str]) -> str | None:
    """O nome da lista de exclusão que aparece no nome da empresa (sem acento e caixa, por trecho), ou None. A regra
    da busca (criterios) e da caixa "Ocultar vagas de empresas excluídas" da página (spec 055)."""
    nome = sem_acento(empresa)
    return next((e for e in excluir if sem_acento(e) and sem_acento(e) in nome), None)


def criterios(v: dict, f: dict) -> list[str]:
    """Motivos pelos quais a vaga fura os filtros do usuário (lista vazia = passa).

    Usa o que já se sabe da vaga: antes da IA, empresa e senioridade do título; depois,
    também modelo de trabalho, senioridade e tipo de emprego lidos na descrição.
    """
    motivos = []
    excluida = empresa_excluida(v.get("empresa"), f["empresas_excluir"])
    if excluida:
        motivos.append(f"Empresa na sua lista de exclusão ({excluida})")
    modelo, m = v.get("modelo_trabalho"), f["modelos"]
    internacional = area_da_vaga(v, f)[0] == "internacional"
    if modelo in MODELOS and not internacional:  # no exterior, vale "aceito morar fora" (elegibilidade)
        nome = MODELOS[modelo]
        onde = f" em {v['local']}" if v.get("local") and modelo != "remoto" else ""
        if not m[modelo]:
            motivos.append(f"{nome}{onde}; você não aceita {nome.lower()}")
        elif modelo != "remoto" and not na_cidade(v, f):
            motivos.append(f"{nome}{onde}; você aceita {nome.lower()} só em {cidade_rotulo(f)}")
    niveis = v["senioridade"] if isinstance(v.get("senioridade"), list) else senioridade_titulo(v.get("titulo"))
    if f["senioridades"] and niveis and not set(niveis) & set(f["senioridades"]):
        motivos.append(f"Senioridade {'/'.join(SENIORIDADES[n] for n in niveis)}; você busca "
                       + "/".join(SENIORIDADES[n] for n in f["senioridades"]))
    tipos = [t for t in v.get("tipo_emprego") or [] if t in TIPOS_EMPREGO]
    if f["tipos_emprego"] and tipos and not set(tipos) & set(f["tipos_emprego"]):
        motivos.append(f"{', '.join(TIPOS_EMPREGO[t] for t in tipos)}; você busca "
                       + ", ".join(TIPOS_EMPREGO[t] for t in f["tipos_emprego"]))
    moeda = str(v.get("moeda") or "").upper()
    moeda_local = MOEDA_DO_PAIS.get(f["localidade"]["pais"])
    if f["moedas_aceitas"] and moeda and moeda != moeda_local and moeda not in f["moedas_aceitas"]:
        motivos.append(f"Paga em {moeda}; fora do seu país você aceita {', '.join(f['moedas_aceitas'])}")
    if f["idiomas_aceitos"]:
        idioma = idioma_da_vaga(v)
        if idioma and idioma not in f["idiomas_aceitos"]:
            motivos.append(f"Vaga em {IDIOMAS.get(idioma, idioma)}; você aceita "
                           + _lista_e([IDIOMAS[i] for i in f["idiomas_aceitos"]]))
    minimo = f["internacional"]["salario_min_anual_usd"]
    if minimo and internacional:
        anual = salario_anual_usd(v)
        if anual and anual < minimo:
            motivos.append(f"Paga até US$ {anual:,.0f} por ano; seu mínimo é US$ {minimo:,.0f}")
    if internacional:
        motivos += elegibilidade(v, f)["motivos"]
    fora_ia = sem_salario(v.get("fora_dos_criterios"))
    if fora_ia:
        motivos.append(fora_ia)
    return motivos


# salário e moeda: a ferramenta confere pela moeda e pelos números (acima); na frase livre da IA não são motivo
_SALARIO = re.compile(r"sal[aá]ri|remunera|pretens[aã]o|\bmoeda|\bsalary|\bcompensation|\bcurrency|\bpay\b|\bpaid\b"
                      r"|\b(?:usd|eur|gbp|brl|cad|chf)\b|r\$|us\$|€|£", re.IGNORECASE)


def sem_salario(texto) -> str:
    """O "fora dos critérios" escrito pela IA sem os trechos sobre salário ou moeda: informado ou não, alto ou baixo,
    em que moeda, nada disso tira a vaga dos critérios (a moeda aceita e o salário mínimo são conferidos acima, pelos
    campos). O texto é cortado em ";", "." e ","; sobra o que fala de outra coisa (local, autorização, residência).
    Sem sobra, devolve "" e a vaga não vai para Fora por esse motivo."""
    partes = [p.strip() for p in re.split(r"[;\n]|\.(?:\s|$)|,\s", str(texto or ""))]
    resto = [p for p in partes if p and not _SALARIO.search(p)]
    return ", ".join(resto).strip(" ,.;")
