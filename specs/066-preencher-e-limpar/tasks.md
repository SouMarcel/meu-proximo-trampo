# Tasks: Preencher o que falta, busca perdida e limpeza semanal

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/api.md](contracts/api.md)

**Ordem**: a do plano (US2 limpeza, US1 leitura, US3 busca perdida). Uma tarefa por vez na worktree.
`[D]` = vai a um funcionário; sem `[D]` = assistente principal.

**Menor mudança** (skill `menor-mudanca-geral`, pedida em 28/12): sem módulo novo (o estado das leituras e da limpeza
vai no `.cache/agendamento.json`, por `agendamento.ler_estado/gravar_estado`) e sem classe de erro nova
(`FonteErro.codigo` 404/410 já diz que o anúncio saiu do ar).

## Fase 1: Base

- [X] T001 [D minor] Preferências `agendamento.completar` e `limpeza_automatica` em `filtros.py`, testes em → agy, GO na tentativa 1
  `tests/test_preferencias_066.py`

## Fase 2: US2, limpeza automática semanal (P2)

**Teste independente**: banco temporário; só saem as vagas fora do funil com 15 dias ou mais.

- [X] T002 [US2] Seletor fora do funil, arquivar uma vaga (apaga anotação e documentos, relê antes), prévia e execução
  em `dash/banco.py`; rotas com confirmação em `dash/servidor.py` e contrato em `dash/API.md`; testes em
  `tests/test_limpeza_automatica.py`
- [X] T003 [D minor] [US2] O relógio roda a limpeza devida (7 dias) em `dash/agendador.py`; comando em `vagas.py`
  (`--completar`, `--limpeza-automatica`, `--dias`, `--confirmar`)

## Fase 3: US1, leitura automática (P1)

**Teste independente**: portal falso e relógio falso.

- [X] T004 [US1] `codigo=e.code` nos downloads de LinkedIn, Nerdin, FullStack e `_comum.baixar_pagina`
  (atalho: Startup Jobs e MyGreenhouse contam como falha comum)
- [X] T005 [D minor] [US1] Fila, tentativas e fora do ar em `dash/banco.py`
- [X] T006 [D minor] [US1] Uma leitura por portal no relógio: 2 h após a busca, 1 a 5 min, bloqueio
  (`agendamento.py`, `vagas.py`, `dash/agendador.py`)
- [X] T007 [D minor] [US1] Busca, "Completar" e Forçar: lote de 3 com 30 s, por portal, fora do ar, retomada sem
  pendentes (`vagas.py`, `agendamento.py`, `dash/buscador.py`)
- [X] T008 [US1] Estado das leituras e da limpeza no `GET /api/agendamento`

## Fase 4: US3, busca perdida (P3)

**Teste independente**: estado armado ontem, relógio hoje 09:00.

- [X] T009 [D minor] [US3] `slot` no lugar de `dia` e busca atrasada em `agendamento.py` e `dash/agendador.py`

## Fase 5: Fechamento

- [ ] T010 [D major] Aba Agendamento e avisos na branch `frontend-react`
- [X] T011 Emenda 5.7.0 da constituição, `AGENTS.md`, `README.md`, skill `buscar-vagas`
- [ ] T012 Validação do [quickstart.md](quickstart.md); teste na branch pessoal com o OK da pessoa

## Dependências

T001 → tudo. T002 → T003. T004, T005 → T006 → T007 → T008. T009 independe das leituras. T010 depende de T002 e T008.
