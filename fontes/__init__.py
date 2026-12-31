"""Fontes de vagas (portais).

Cada fonte é um módulo nesta pasta com:

    NOME = "indeed"              # nome usado em config.json -> "fontes"
    PLATAFORMA = "Indeed"        # como aparece no dashboard
    AREAS = ("nacional", "internacional")   # opcional: buscas que o portal atende (ausente = as duas)
    POR_PAIS = True              # opcional: False = portal sem filtro de país (fontes do exterior), que
                                 # roda só na consulta internacional global, uma por cargo
    GLOBAL = True                # opcional: portal por país que também roda na consulta global
                                 # ("mundo todo"), além das consultas por país (ex.: LinkedIn)
    POR_REGIAO = True            # opcional: portal que procura por região (spec 047); recebe a consulta com
                                 # "regiao" (nome em inglês, ex. "European Union") e pais vazio. Sem ele, o portal
                                 # não recebe as consultas por região (o Indeed exige um país)
    TERMOS = "…"                # opcional: resumo dos termos de uso, mostrado no painel

    def buscar(consulta: dict, horas: int, por_termo: int) -> tuple[list[dict], list[str]]:
        '''consulta (montada por filtros.consultas): termo, pais (nome do jobspy, ex.
        "brazil"), pais_nome (em português, ex. "Brasil"), local (texto ou None = país
        inteiro), raio_km (ou None), remoto (bool) e, na busca na cidade, cidade e estado
        separados. Devolve (vagas, erros). Cada vaga no formato comum:
        id, titulo, empresa, local, remoto, publicada_em (AAAA-MM-DD), url,
        url_candidatura, salario, tipo, descricao, plataforma. Opcionais, quando o portal
        informa: restricao_local (onde a pessoa precisa estar), moeda (código de 3 letras),
        ats (greenhouse, lever, ashby), idioma (código de 2 letras), modelo_trabalho
        (remoto, hibrido, presencial; a análise da IA pode corrigir) e tipo_emprego (lista
        com os códigos de filtros.TIPOS_EMPREGO).
        Na consulta global (POR_PAIS = False ou GLOBAL = True), pais e local vêm vazios e "empresas" traz as
        empresas acompanhadas.'''

Opcional, para portais cuja busca não traz a descrição:

    def descrever(vaga: dict) -> str:
        '''A descrição completa da vaga. O vagas.py só chama para as vagas que vão para
        o relatório (as que já estão no dashboard não gastam consulta); se levantar um
        erro, a vaga segue com o que já tinha.'''

Opcionais, para portais que limitam os pedidos (ex.: LinkedIn):

    AGRUPAR = True               # o vagas.py junta as consultas de um mesmo grupo numa só: a consulta chega com
                                 # "termos" (os cargos desta parte), "termo" (a expressão de filtros.expressao_or,
                                 # com as aspas de cada cargo) e "agrupada": True
    MAX_DESCRICOES = 20          # no máximo N chamadas a descrever() por busca (contando as que falham); a fila
                                 # começa pelas vagas do dashboard com descricao_pendente desta plataforma, e as
                                 # candidatas que ficarem sem texto saem com descricao_pendente = True

    def espera() -> dict | None:
        '''{"ate": ISO, "motivo": texto} enquanto o portal está em espera depois de um bloqueio; None fora dela.
        Na espera, buscar() devolve ([], [aviso]) na primeira consulta da busca e ([], []) nas outras, e
        descrever() devolve a descrição que a vaga já tinha, sem pedido.'''

    def parada() -> bool:
        '''Verdadeiro se o portal bloqueou nesta busca ou está em espera: a vaga sem texto fica pendente (e não
        é um erro da vaga).'''

Portais com login (spec 041): a busca só aparece depois do login, feito pela pessoa na janela da ferramenta.
O módulo tem também COM_LOGIN = True, ROTULO, URL_LOGIN, URL_BUSCA, DOMINIOS, ORIGENS, ORIGENS_SSO, AVISO_RISCO,
AVISO_LOGIN e logado(url); as regras comuns (só na busca da página, aba, espera do login, conexão) ficam em
fontes/_sessao.py. Fora da busca da página, o vagas.py deixa o portal de fora com um aviso.

O `id` precisa ser estável entre buscas (é ele que impede a mesma vaga de voltar).
Use o identificador do próprio portal; para portais novos, prefixe com o nome da
fonte (ex.: "gupy-12345") para não colidir com outros portais.

Para adicionar um portal: crie fontes/<nome>.py seguindo esse contrato e registre
abaixo em FONTES.
"""
from . import (ats, ey, fullstack, getonboard, gupy, himalayas, indeed, infojobs, jobbol, jobgether, jobicy, linkedin,
               mygreenhouse, nerdin, remoteok, remotive, startupjobs, vagascom, weworkremotely)

FONTES = {indeed.NOME: indeed, gupy.NOME: gupy, nerdin.NOME: nerdin, infojobs.NOME: infojobs, vagascom.NOME: vagascom,
          jobbol.NOME: jobbol,
          ey.NOME: ey, linkedin.NOME: linkedin, startupjobs.NOME: startupjobs, jobgether.NOME: jobgether,
          fullstack.NOME: fullstack,
          # portal com login (spec 041): só na busca da página, ligado em "Portais com login"
          mygreenhouse.NOME: mygreenhouse,
          # do exterior, sem filtro de país: ligadas no painel da busca internacional
          remotive.NOME: remotive, himalayas.NOME: himalayas, remoteok.NOME: remoteok, jobicy.NOME: jobicy,
          weworkremotely.NOME: weworkremotely, getonboard.NOME: getonboard, ats.NOME: ats}
