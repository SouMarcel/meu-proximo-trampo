# Implementation Plan: Preencher o que falta, busca perdida e limpeza semanal

**Branch**: `066-preencher-e-limpar` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

## Summary

Três comportamentos no relógio que já existe (`dash/agendador.py`, spec 064): limpeza automática semanal, busca
perdida que roda ao abrir e leitura automática das descrições (uma por portal, a cada 1 a 5 min, 2 h depois da última
busca). As decisões ficam em funções puras (relógio e sorteio injetados), num módulo novo `leituras.py`; o relógio só
executa. Decisões em [research.md](research.md), dados em [data-model.md](data-model.md), contrato em
[contracts/api.md](contracts/api.md), validação em [quickstart.md](quickstart.md). Mapa do código atual em
[delegacao/levantamento.md](delegacao/levantamento.md).

## Technical Context

**Language/Version**: Python 3 (biblioteca padrão); front React na branch `frontend-react`
**Primary Dependencies**: nenhuma nova
**Storage**: `dash/dados/candidaturas.db` (campos novos na vaga), `config.json` (preferências), `.cache/leituras.json`
**Testing**: `python -m unittest discover -s tests`; portal falso, relógio e sorteio injetados
**Target Platform**: Windows primeiro; dashboard local
**Project Type**: ferramenta local com servidor HTTP e página
**Constraints**: nada roda com o dashboard fechado; nunca busca, leitura e limpeza ao mesmo tempo
**Scale/Scope**: centenas de vagas; cerca de 20 leituras por hora por portal no máximo

## Constitution Check

| Princípio | Situação |
|---|---|
| I. Dados locais | OK: tudo fica em arquivos locais fora do Git |
| IV. Só fatos | OK: nada é inventado; só o texto do anúncio é gravado |
| V. A pessoa decide | OK com ressalva: a limpeza automática e as leituras só rodam depois de ligadas pela pessoa; ligar a limpeza exige prévia e confirmação. Emenda PATCH (5.6.1) registra que essa confirmação vale para as execuções seguintes |
| VI. Portais | OK: uma leitura por vez, intervalo sorteado, pausa do portal respeitada, parada no primeiro bloqueio e espera; portal com login e portal sem leitura de página ficam de fora |
| Termos contrários (FullStack) | A leitura automática vale só para portal ligado nas fontes da pessoa; regras de pausa e bloqueio iguais |

Sem violação a justificar. Reconferido depois do desenho: igual.

## Project Structure

```text
leituras.py             # novo: fila, próxima leitura, limpeza devida, estado em .cache (funções puras + E/S)
agendamento.py          # busca perdida (decidir_agendada), retomada sem descrições
dash/agendador.py       # ordem no tick: limpeza, busca, leitura
dash/banco.py           # seletor fora do funil, arquivar apagando anotação e documentos, tentativas
vagas.py                # ler uma descrição automática, lote da busca, completar por portal, comando
filtros.py              # preferências novas: agendamento.completar, limpeza.automatica
fontes/*.py             # erro "anúncio fora do ar" (404/410)
dash/servidor.py, dash/buscador.py, dash/API.md
tests/test_leituras.py (novo), test_agendamento.py, test_limpeza.py, test_busca.py
frontend-react          # aba Agendamento e aviso "cole a descrição" / "anúncio fora do ar"
```

**Structure Decision**: a mesma organização da spec 064; um módulo novo só para as regras novas.

## Quem faz o quê

| Parte | Quem |
|---|---|
| Arquivar apagando anotação e documentos; confirmação ao ligar; emenda da constituição | assistente principal (apaga dados) |
| Preferências, funções puras de `leituras.py`, erro de anúncio fora do ar, busca perdida, rotas e comando | funcionários (agy e Copilot, um por vez, por `delegar.py`) |
| Front React | funcionário, na worktree da `frontend-react` |
| Validação de cada entrega, testes, commits | assistente principal |

## Ordem de entrega

1. Limpeza automática (menor dependência; reduz a fila antes das leituras).
2. Leitura automática.
3. Busca perdida.
4. Página, documentação e emenda.
