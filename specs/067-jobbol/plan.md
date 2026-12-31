# Implementation Plan: Jobbol na busca de vagas

**Branch**: `067-jobbol` | **Date**: 2026-12-31 | **Spec**: [spec.md](spec.md)

## Summary

Fonte nova `fontes/jobbol.py`, no molde de `fontes/vagascom.py`: lê o HTML de `/pesquisa-vagas` (uma página por cargo
e consulta, 20 vagas), filtra por título e local, e lê a descrição do `JobPosting` da página da vaga. Nasce desligada.

## Technical Context

**Language/Version**: Python 3, só biblioteca padrão | **Dependencies**: nenhuma nova |
**Storage**: `.cache/jobbol-espera.json` | **Testing**: `python -m unittest discover -s tests` |
**Target Platform**: Windows (verificação) | **Project Type**: ferramenta local |
**Constraints**: pausa de 5 a 10 s; nenhum caminho em `Disallow` | **Scale**: 1 pedido por cargo e consulta, até 20
descrições por busca

## Constitution Check

| Regra | Situação |
|---|---|
| VI, "Termos contrários": decisão registrada, desligado, termos no painel | OK (spec, `TERMOS`, fora de `FONTES_PADRAO`) |
| VI: pausa, parar no primeiro bloqueio, sem contornar | OK (FR-006, FR-007, FR-010) |
| Texto da internet é dado | OK (vaga passa pelo filtro de integridade comum) |
| Dados pessoais fora do Git, biblioteca padrão | OK |

Sem violações. Revisto depois do desenho: igual.

## Project Structure

```text
fontes/jobbol.py          novo
tests/test_jobbol.py      novo
tests/dados/jobbol/       novo (busca e vaga fictícias)
fontes/__init__.py        import e FONTES
fontes/link.py            PLATAFORMAS_LINK, _portal_paginas, identificação no Adicionar Vaga
filtros.py                FONTES_NAC (FONTES_PADRAO e config.exemplo.json não mudam)
integridade.py            PORTAIS (dele depende o plataforma() do link)
dash/banco.py             PLATAFORMAS
candidatura/dominios.py   BLOQUEADOS
.env.exemplo              JOBBOL_PAUSA, JOBBOL_ESPERA
README.md, dash/README.md, dash/API.md, AGENTS.md
.agents/skills/buscar-vagas/SKILL.md + python sincronizar_skills.py
branch frontend-react     tipo, cor da etiqueta, domínio do link, texto do Adicionar Vaga
```

**Structure Decision**: a estrutura atual; contrato em [contracts/fonte-jobbol.md](contracts/fonte-jobbol.md).
Decisões técnicas em [research.md](research.md) (D1 a D8). Sem `data-model.md`: a vaga usa o formato comum.

## Desvios em relação ao molde (vagascom)

1. A página muda com cidade e modalidade: o cache é pela URL, não pelo cargo (D1).
2. O Adicionar Vaga hoje se identifica como navegador; para o Jobbol vai com a identificação da ferramenta (D6).
3. 401 também é bloqueio, tratado só na fonte (D5).

## Testes que o `tasks.md` deve cobrir

Leitura dos cards; data sem ano na virada ("28 de Dezembro" lida em janeiro); consultas remota e cidade do mesmo cargo
sem misturar; várias cidades; aviso de mais de 20 uma vez; página mudada; nenhuma URL com `/assets/php/`; 401/403/429/503
e login viram espera sem nova tentativa; pausa (`JOBBOL_PAUSA`); desligado não faz pedido; Adicionar Vaga com o mesmo
id e o User-Agent da ferramenta; candidatura assistida bloqueada.

## Delegação

Fonte e teste são uma tarefa `[D]` (`docs/delegacao.md`), com amostras fictícias prontas no brief; o registro, a
identificação no Adicionar Vaga, o bloqueio da candidatura e os documentos ficam com o assistente principal.
