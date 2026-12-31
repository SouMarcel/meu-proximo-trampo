# Feature Specification: Jobbol na busca de vagas

**Feature Branch**: `067-jobbol`

**Created**: 2026-12-30

**Status**: Aprovada em 2026-12-31

**Input**: User description: "adicionar novo portal de pesquisa de vagas. https://www.jobbol.com.br/. verifique a
viabilidade, antes do scrapper verifique se existe serviço de MCP ou API." Decisão de 30/12/2026, depois da pesquisa:
abrir a spec assumindo o risco dos termos.

## Contexto

O Jobbol é um portal brasileiro de vagas, publicadas por empresas e parceiros. A busca e a página da vaga são
públicas. Não foi encontrada API nem MCP para quem procura vaga (research R1).

- **Os termos de uso proíbem acesso automatizado** (research R2). Vale a constituição VI, "Termos contrários": entra
  por decisão explícita da pessoa (esta spec), com os termos resumidos no painel, **desligado por padrão**, com pausa,
  parada no primeiro bloqueio e sem contornar.
- **O robots.txt libera a busca e a vaga, mas bloqueia o caminho da paginação** (research R3 e R6). Por isso cada
  consulta traz **no máximo as 20 vagas mais recentes**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Vagas do Jobbol na busca de sempre (Priority: P1)

Com o Jobbol ligado, a busca traz as vagas recentes dos cargos da pessoa, com a etiqueta "Jobbol".

**Independent Test**: páginas simuladas; vagas com título, empresa, local, modelo, data e link.

**Acceptance Scenarios**:

1. **Given** o Jobbol ligado, **When** a pessoa busca, **Then** as vagas entram com a etiqueta "Jobbol".
2. **Given** a mesma vaga achada por duas consultas, **When** a busca termina, **Then** ela aparece uma vez.
3. **Given** a janela de tempo, **When** a busca roda, **Then** vagas mais antigas que ela não entram.
4. **Given** uma consulta com mais de 20 resultados, **When** as 20 lidas estão todas dentro da janela, **Then** a
   pessoa é avisada de que podem existir outras.

### User Story 2 - Desligado por padrão, com os termos à vista (Priority: P1)

**Acceptance Scenarios**:

1. **Given** uma configuração nova ou sem o Jobbol na lista, **When** a pessoa busca, **Then** nenhum pedido vai a ele.
2. **Given** o painel "Filtros da busca", **When** a pessoa vê o Jobbol, **Then** lê que os termos proíbem acesso
   automatizado e que só as 20 vagas mais recentes de cada consulta são lidas.

### User Story 3 - Pausa, bloqueio e espera (Priority: P1)

**Acceptance Scenarios**:

1. **Given** um bloqueio, **When** o portal recusa um pedido, **Then** não há nova tentativa, o Jobbol sai da busca e
   fica em espera, e as vagas já lidas seguem.
2. **Given** o Jobbol em espera, **When** a pessoa busca, **Then** a ferramenta pergunta antes de seguir sem ele.

### User Story 4 - Descrição e Adicionar Vaga (Priority: P2)

A descrição é lida só das vagas que entram no dashboard. Um link de vaga do Jobbol colado no Adicionar Vaga entra com
o mesmo id da busca.

### Edge Cases

- **Data sem ano** ("28 de Dezembro"): uma data que cairia no futuro é do ano anterior.
- **Resultados substitutos** (o site não acha o local ou o cargo): só entram vagas cujo título bate com o cargo e cujo
  local ou modelo bate com a consulta.
- **Vaga em várias cidades** ("São Paulo, SP e mais 9 cidades"): uma vaga só, pelo id.
- **Vaga remota na consulta da cidade**: entra pela regra de sempre das vagas remotas.
- **Vaga de site parceiro**: entra com o link do Jobbol.
- **Página mudou** (sem cards e sem a marca de lista vazia): aviso, e a busca segue com os outros portais.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: O Jobbol MUST ser um portal da busca nacional, **desligado por padrão**; a lista de portais escolhida
  pela pessoa não muda.
- **FR-002**: MUST atender as consultas da cidade, remota e do país, uma página por cargo e consulta, ordenada por data.
- **FR-003**: A ferramenta MUST NOT fazer pedido a `/assets/php/` nem a outro caminho em `Disallow` no robots.txt.
- **FR-004**: Cada vaga MUST trazer o que a página informa: título, empresa, local, modelo, data e link.
- **FR-005**: A descrição MUST vir dos dados da página da vaga, só das vagas que entram no dashboard, até 20 por busca.
- **FR-006**: Pausa sorteada de 5 a 10 s entre os pedidos, ajustável por `JOBBOL_PAUSA` (3 a 60 s), com linha
  comentada no `.env.exemplo`.
- **FR-007**: No primeiro bloqueio (401, 403, 429, 503 ou pedido de login): sem nova tentativa, fora do resto da
  busca, em espera pelo tempo de `JOBBOL_ESPERA` (60 a 2880 minutos, padrão 360), aviso com o fim da espera e
  pergunta antes da próxima busca sem ele. O pedido de descrição por clique da pessoa segue a regra da spec 066.
- **FR-008**: O id MUST ser `jobbol-<número da vaga>`. O Adicionar Vaga MUST reconhecer links
  `jobbol.com.br/vaga/<número>…`, com plataforma "Jobbol" e o mesmo id.
- **FR-009**: O resumo dos termos no painel e o README MUST dizer que os termos proíbem acesso automatizado, que não há
  API oficial e que só a primeira página de cada consulta é lida.
- **FR-010**: A ferramenta MUST se identificar como sempre, sem se passar por navegador.
- **FR-011**: A candidatura assistida (spec 027) MUST ficar **bloqueada** em `jobbol.com.br`: os termos citam scripts
  e extensões para interagir com a plataforma, e `/candidatura/` está em `Disallow`.
- **FR-012**: Etiqueta "Jobbol" no dashboard (front na `frontend-react`), `dash/README.md`, `dash/API.md`, README,
  AGENTS.md e skill buscar-vagas.

### Key Entities

- **Espera do Jobbol**: `.cache/jobbol-espera.json`, fora do Git, com o fim e o motivo.

## Success Criteria *(mandatory)*

- **SC-001**: Com o Jobbol desligado (o padrão), nenhum pedido vai a ele e a busca sai igual à de antes.
- **SC-002**: Num bloqueio simulado, zero novas tentativas e nenhum pedido automático durante a espera.
- **SC-003**: Uma busca faz no máximo um pedido de lista por cargo e consulta, e 20 de descrição.
- **SC-004**: Zero pedidos a caminhos bloqueados pelo robots.txt.

## Assumptions

- **Desligado por padrão** e termos assumidos: decisão da pessoa em 30/12/2026.
- **Só a área nacional.**
- **20 vagas por consulta bastam para uma busca diária**: os cargos com muitas vagas novas por dia perdem as demais.
- **Formato** visto em 28 e 30/12/2026; se mudar, a ferramenta avisa e segue com os outros portais.
- **Constituição**: sem emenda.
- **Verificação**: só no Windows.
