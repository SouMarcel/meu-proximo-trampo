# Levantamento da spec 066

## 1. Agendamento

- `agendamento.py:19` `horario_de_hoje(ag, agora) -> datetime`: monta o horário local do dia; padrão seguro é 08:00.
- `agendamento.py:30` `manual_recente(historico, h) -> dict | None`: procura busca manual página/terminal/chat até 4 horas antes do horário, concluída ou rodando.
- `agendamento.py:64` `decidir_agendada(ag, agora, estado, historico) -> tuple[str | None, str | None]`: devolve perdida depois de 15 minutos além do horário, pulada por busca manual recente ou rodar; não roda duas vezes no mesmo dia registrado.
- `agendamento.py:108` `ler_estado()/gravar_estado()` e `agendamento.py:135` `registrar_evento()`: persistem `.cache/agendamento.json` com `dia` e até 30 eventos de histórico.
- `agendamento.py:146` `ler_retomadas()/gravar_retomadas()` e `agendamento.py:175` `apagar_retomadas()`: persistem `.cache/retomadas.json`, com gravação atômica.
- `agendamento.py:183` `depois_da_busca()` e `agendamento.py:252` `registrar_retomadas(...) -> dict`: calculam a retomada de 6 horas após bloqueio/pendências; não incluem as leituras automáticas novas.
- `agendamento.py:281` `retomadas_devidas(...) -> tuple[list[str], dict, list[dict]]`: vence retomadas por horário, preserva encerramento após 24 h sem agendamento e adia enquanto o portal está em espera.
- `agendamento.py:375` `estado_para_pagina(...) -> dict`: monta estado, próxima busca, retomadas e histórico para a página.
- `dash/agendador.py:42` `class Agendador`: relógio em thread a cada 30 segundos.
- `dash/agendador.py:61` `ocupado() -> bool`: bloqueia agendamento se houver busca, trava de vagas, completar ou `_LEITURA` ativa.
- `dash/agendador.py:72` `estado(...) -> dict`; `dash/agendador.py:89` `tick(...)`: decide agendada, registra o dia e inicia retomada com livre/ocupado.
- `dash/agendador.py:124` `_tentar(...) -> bool`: inicia `BUSCA.iniciar(origem="agendada")`, registra rodou/falha e marca o dia.
- `filtros.py:661` `HORARIO_PADRAO`, `agendamento_padrao()` e `_agendamento_cfg()`; padrões `{ligado: False, horario: "08:00", continuar: False}`.
- `filtros.py:689` `validar_agendamento(e, atual)` e `filtros.py:705` `salvar_agendamento(entrada)`: campos ausentes ficam como estão, horário HH:MM, grava só `config["agendamento"]`.
- `vagas.py:1036` `cmd_agendamento(args) -> int`: aceita `--ligar HH:MM`, `--desligar`, `--continuar sim|nao` e `--cancelar-retomada`.

## 2. Histórico de buscas

- `vagas.py:108` `_arq_historico()` aponta para `.cache/buscas-historico.json`; `vagas.py:155` `ler_historico()` lê até a lista mais nova.
- `vagas.py:164` `_gravar_historico(dados)`: acrescenta no começo e mantém 20 registros.
- `vagas.py:196` `TravaBusca.__enter__/__exit__`: grava busca em `.cache/busca.json` e chama o histórico no fim.
- Campos: `origem`, `inicio`, `fim`, `situacao`, além de `pid`; `origem` vem de `TravaBusca`, usada por página, agendada, retomada, terminal ou chat.
- A origem `"completar"` existe no decorador `vagas.py:563`, mas não usa `TravaBusca`: é uma opção do LinkedIn decorada de origem e não cria uma busca de portal nem entra no histórico como nova busca.

## 3. Leituras de descrições

- `vagas.py:509` `ler_descricoes(...) -> list[dict]`: lê pendências do banco antes das candidatas novas, do mais recente para o mais antigo, respeitando `MAX_DESCRICOES`.
- `vagas.py:554` `fontes_com_pendentes()` e `contar_pendentes()`: apenas fontes limitadas com `descrever()`, hoje LinkedIn, Nerdin, InfoJobs, Vagas.com, FullStack e EY têm limites definidos em módulos.
- `vagas.py:564` `completar_pendentes(...) -> dict`: lê só pendentes, mas hoje bloqueia se qualquer portal listado estiver em espera e usa o limite por busca.
- `vagas.py:582` `_LEITURA = threading.Lock()`; `vagas.py:586` `descrever_uma(vid) -> dict`: leitura única para Forçar, sem busca ativa ou espera.
- `vagas.py:621` `PAUSA_LEITURA_MIN=3`; `vagas.py:648` `leitura_livre()`; `vagas.py:650` `pausa_leitura(plataforma)`: piso de 3 s ou pausa configurada, com LinkedIn em 30-600 s.
- `dash/banco.py:547` `pendentes_de_descricao(plataforma) -> list[dict]`: fila triagem pendente, sem etapa, com `descricao_pendente`, ordenada pela mais recente.
- `dash/banco.py:555` `completar_descricao(...) -> dict | None`: grava texto/tipo e remove pendência; texto vazio também remove a pendência pelo fluxo atual.
- `dash/buscador.py:352` `class Completar` e `_rodar()`: ação só de completar; `filtros.py:934` `FONTES_LIMITADAS` hoje contém LinkedIn/Indeed.
- Fontes com `descrever`: EY, FullStack, InfoJobs, LinkedIn, MyGreenhouse, Nerdin, Startup Jobs e Vagas.com.
- `_comum.py:232` `gravar_espera()` cria/atualiza `.cache/<portal>-espera.json`; `_comum.py:244` `ler_espera()` devolve ate/motivo pelo período configurado.
- `parada()` marca bloqueio local e/ou espera em LinkedIn, InfoJobs, Vagas.com, Nerdin, FullStack, EY e MyGreenhouse; exceções de busca são convertidas em espera onde o módulo implementa `_bloquear()`.
- Sem `descrever`: Gupy, Indeed, JobGether, RemoteOK, Remotive, Himalayas, Jobicy, Get on Board, We Work Remotely e fontes ATS sem detalhe próprio.
- Portais com login: somente MyGreenhouse (`COM_LOGIN=True`); fica fora da busca pelo terminal/chat e das leituras automáticas previstas pela spec.
- JobGether não tem `descrever`: a página pede colagem.
- LinkedIn/InfoJobs/Vagas.com/Nerdin/FullStack/MyGreenhouse/EY: em parada devolvem a descrição já conhecida ou vazia, sem novo pedido. Startup Jobs levanta `StartupJobsErro` se não encontrar a vaga; exceções HTTP/404 não são convertidas uniformemente em “fora do ar”.

## 4. Retomada

- `dash/buscador.py:158` `Busca.iniciar(...)`: retomada recebe só um portal e lista `faltaram`; `vagas.py:711` `cmd_buscar(args)`: fluxo de terminal.
- `dash/buscador.py:282` `Busca._rodar(...)`: usa `v.executar(..., so_consultas=...)`, grava o resultado e registra retomadas.
- `agendamento.py:281` `retomadas_devidas()`: só rende retomada quando passou o horário e o portal não está em espera.
- `vagas.py:341` `executar(...)` faz consultas; `vagas.py:509` `ler_descricoes(...)` roda dentro da busca após consultas, em `vagas.py:466`.
- Na retomada da página, `dash/buscador.py:210` passa só consultas faltantes e `vagas.executar` lê descrições do portal pelo fluxo normal.
- Completar também usa `ler_descricoes` e não busca novas vagas; hoje não há fila automática separada.

## 5. Limpeza

- `dash/banco.py:1055` `grupo_limpeza(v, crit, dia) -> tuple[str, int] | None`: classifica fora/pendente/visitada/encerrada/aplicada; preserva funil salvo/entrevista/proposta e contratado.
- `dash/banco.py:1103` `prever_limpeza(...) -> dict`: conta por grupo sem gravar.
- `dash/banco.py:1129` `limpar(...) -> dict`: reaplica a conta, cria backup diário e arquiva ou muda sem resposta.
- `dash/banco.py:1016` `FICHA_CURTA` e `dash/banco.py:1029` `_ficha_curta(doc)`: corta descrição, análise e outros campos, mantendo identidade/datas/etapa/anotação/currículos/documentos/kit.
- `curriculo_ia.py:540` `documentos_da_vaga(vaga) -> list[dict]` e `curriculo_ia.py:481` `apagar_lote(nomes) -> list[dict]`: listas documentos ligados à vaga e apagam em lote por renomeação/restauração.
- `dash/banco.py:1160-1180`: chama `apagar_lote`; falha mantém a vaga inteira em `nao_arquivadas`; sucesso grava contagem em `documentos_apagados` e remove `curriculos/documentos`.
- O código atual não apaga `anotacao` da ficha curta e não altera relatos, `reprovacao.json`, respostas gerais ou currículos sem vaga.
- Rotas: `dash/servidor.py:1025-1042` `_limpeza()` implementa GET, PUT, GET prévia e POST aplicar.
- `filtros.py:596` `limpeza_padrao()`; `_limpeza_cfg()` completa formatos; `validar_limpeza()` aceita dias 1-365 e códigos válidos; `salvar_limpeza()` grava só `limpeza`.
- `banco.inserir_vagas()` usa o id: `dash/banco.py:921` não insere id já existente; `IndiceVistas` em `dash/banco.py:253` reconhece também fichas arquivadas e links relacionados.
- A ficha arquivada fica fora das listas, mas `atualizar_usuario` remove `arquivada_em` ao mudar etapa, permitindo retorno ao funil; uma busca só não recria o id já presente.

## 6. API

- Agendamento: `dash/servidor.py:1044-1063` `_agendamento()` expõe `GET /api/agendamento`, `PUT` local e `DELETE /api/agendamento/retomadas/<nome>`.
- Contrato agendamento: `dash/API.md:384-398`.
- Limpeza: `dash/servidor.py:1021-1042`; contrato em `dash/API.md:450-475`.
- Completar: `dash/servidor.py:625` `POST /api/busca/pendentes`; estado em `servidor.py:1260`; contrato em `dash/API.md:375-379`.
- Colar descrição da página: `dash/servidor.py:912-923`; rota `PUT /api/vagas/<id>/descricao`, no mesmo bloco de busca descrições.

## 7. Análise automática

- `dash/analise.py:398` `Fila.pedir() -> bool`: agenda a thread se houver IA ligada.
- `dash/analise.py:118` `precisa(v) -> bool`: exige `analise_status="pendente"`, descrição não vazia e ausência de `descricao_pendente`.
- `dash/servidor.py:1085/1099` chama `FILA.pedir()` após vagas novas no link/busca que passam `precisa()`.
- `dash/buscador.py:389-399` completar chama `FILA.pedir()` se houve completadas.
- `dash/analise.py:639-686`: lote de 10/5/3/1, pausa `ANALISE_PAUSA`, recusa 429 reduz lote e espera.

## 8. Testes existentes

- `tests/test_agendamento.py`: configuração, validação, relógio, retomadas, bloqueios, portais em espera, histórico e rotas/comando; usa `mock.patch`, datetimes reais passados a `tick` e portal `PortalFalso`.
- `tests/test_limpeza.py`: critérios, grupos, datas, destaques, ficha curta, backup, documento aberto, API e comando; usa banco/config/temp/currículos falsos e `DIA="2026-06-30"`.
- `tests/test_busca.py`: fonte falsa, limite de descrições, pendências, completar sem busca nova, espera e 404; usa `mock.patch.object` e diretórios temporários.
- `tests/test_forcar_descricao.py`: busca em andamento, bloqueio/espera, erro/vazio, LinkedIn, IA falsa e relógio/sleep falsos.
- `tests/test_pausa_portal.py`: faixa e aleatoriedade da pausa com `_comum.random.uniform`, `_comum.time.sleep` falso e espera por portais.
- `tests/test_analise.py` não existe como arquivo; a fila está coberta em `test_forcar.py`, `test_forcar_descricao.py`, `test_busca.py` e `test_ia.py`.

## Riscos para a spec

- **FR-002/FR-008:** não existe fila automática nem estado persistido de fim da última busca/próxima leitura/leituras por dia.
- **FR-001/FR-009/FR-010/FR-014:** agendamento só tem ligado/horário/continuar; limpeza só tem critérios manuais; não há opção automática, confirmação, última limpeza ou próximo dia.
- **FR-003/FR-011:** `grupo_limpeza` exclui `origem="manual"` e a limpeza atual usa grupos/idades manuais; não implementa diretamente “fora do funil há 15 dias, inclusive manual”.
- **FR-005:** `Completar` consulta qualquer espera global antes e pode travar todos os portais; não há lista independente de espera por portal.
- **FR-006:** não há contador de três tentativas, intervalo mínimo de duas horas entre tentativas nem marca “anúncio fora do ar”.
- **FR-007/FR-007a:** buscar ainda pode ler pendências junto com candidatas e usar `MAX_DESCRICOES`; não separa automaticamente 30 s/3 vagas da retomada da fila automática.
- **FR-012/FR-013:** a limpeza atual pode apagar documentos antes de virar ficha curta, mas `_ficha_curta()` mantém a anotação; a rotina automática precisa diferenciar e apagá-la em vez disso.
- **FR-016/FR-017:** a lógica atual marca o dia perdido/pulada em `estado["dia"]` e usa apenas busca manual recente; não há claramente uma recuperação perdida independente de dia seguinte para todos os dias e a 4 h cobre manual/atrasada conforme FR.
