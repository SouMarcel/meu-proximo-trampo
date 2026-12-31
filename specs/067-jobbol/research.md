# Research: Jobbol (www.jobbol.com.br)

Pesquisa de 28 e 30/12/2026, só na parte pública, com poucos pedidos espaçados (roteiro `docs/novo-portal.md`).

## R1. API ou MCP oficial

Não encontrado: nem no `llms.txt`, nem na busca na web; `/.well-known/mcp.json` respondeu 404 e `/feed`, 403 a um
leitor de páginas genérico. `/api`, `/developers`, `/docs` e `/rss` não foram testados. A "Integração com ATS"
(`empresas.jobbol.com.br/jobbol-conecta`) é o caminho contrário: vagas de empresas entrando no Jobbol.

## R2. Termos de uso

`/termos-uso`, seção 5 "Responsabilidades do usuário": "Não utilizar mecanismos automatizados (bots, scripts,
extensões) para acessar, interagir ou sobrecarregar a plataforma". Proíbem a consulta automatizada.

**Decisão**: entra por decisão explícita da pessoa em 30/12/2026 (constituição VI, "Termos contrários").

## R3. robots.txt

Na regra `User-agent: *`, `Disallow` em `/assets/php/`, `/curriculo/`, `/tmp/`, `/vendor/`, `/candidatura/`,
`/login?`, `/l/` e outros caminhos de conta. `/pesquisa-vagas` e `/vaga/` não são bloqueados. Um comentário diz
"Pesquisa e Agente permitidos" (os robôs de treinamento são bloqueados por nome) e outro reclama de um robô que
varria `/vaga/*` a cada 2 s.

## R4. Identificação

Um leitor de páginas genérico levou 403 na página inicial, na busca, nos termos, no sitemap e no feed. A ferramenta,
identificada como `meu-proximo-trampo (ferramenta local de busca de vagas)`, recebeu 200 em todos os pedidos desta
pesquisa. O site filtra alguns robôs e pode passar a filtrar este.

## R5. Lista

- `GET /pesquisa-vagas?cargo=…&cidade=…&estado=…&modalidade=…&sort=data_desc`: HTML com 20 cards `article.card-vaga`.
- Campos do card: `data-id-vaga`, título (`h3.vaga-titulo`), empresa (`p.vaga-empresa`), local ("Cidade, UF", às vezes
  "… e mais N cidades"), modalidade (Presencial, Remota, Híbrida), data ("28 de Dezembro", sem ano), link
  `/vaga/<id>-<slug>` (às vezes com `?cidade=`).
- O HTML traz `window.__JB_SSR_LISTA = {"proximo":20,"total":N,"local_nao_resolvido":…,"resgate":…,"vazia":…}`.
- Busca sem cidade com `modalidade=Remota` funciona (24 vagas para "analista").
- Quando não acha o local ou o cargo, o site pode mostrar resultados substitutos (`local_nao_resolvido`, `resgate`).
- Outros filtros da página: raio (`radius`), PCD, área, escolaridade, experiência.

## R6. Paginação

As vagas além das 20 primeiras vêm de `/assets/php/buscar-vagas-redis.php` (reserva `buscar-vagas.php`), **bloqueados
pelo robots.txt**. Na página liberada, `offset` é ignorado.

**Decisão**: só a primeira página. Nenhum pedido a `/assets/php/`.

## R7. Página da vaga

`GET /vaga/<id>-<slug>`: JSON-LD `JobPosting` com `title`, `description` (HTML), `datePosted` (com ano e hora),
`validThrough`, `hiringOrganization.name`, `jobLocation`, `employmentType`, `baseSalary`, `directApply` e
`identifier.value` (o id com prefixo `v`).

## R8. Id

O número da URL e de `data-id-vaga`. O `data-jobkey` é outro número. O slug pode não bater com o título.

## R9. Bloqueio

Não observado com a identificação da ferramenta. A candidatura pede login.

## Decisões técnicas (plano, 31/12/2026)

- **D1. Cache por URL**: a lista muda com cargo, cidade e modalidade. Alternativa (cache por cargo, como no
  Vagas.com) misturaria as consultas.
- **D2. Consultas**: remota manda `modalidade=Remota`; cidade manda `cidade` e `estado` em sigla (converter com
  `_comum.UFS`); país não manda nenhum. Sem `radius`. O modelo vem do card e é filtrado por `consulta["modelos"]`.
  Card com "e mais N cidades" na consulta da cidade entra (o nome mostrado pode ser outro).
- **D3. Data**: "DD de Mês" no ano atual; se cair depois de hoje, ano anterior.
- **D4. Avisos**: "pode haver outras" uma vez por busca, quando `total` > 20 e as 20 estão na janela, nunca com
  `resgate` ou `local_nao_resolvido`. Página mudada: sem cards e sem `__JB_SSR_LISTA`, ou `total` > 0 sem cards.
- **D5. Bloqueio**: `_comum.baixar_pagina` com `sinais_login=("/login",)`; o 401 é tratado na fonte, sem mudar
  `_comum.BLOQUEIOS`.
- **D6. Adicionar Vaga**: `link._baixar` se identifica como navegador. `_ler_portal_paginas` passa o `AGENTE` da fonte
  quando o módulo tiver um (InfoJobs e Vagas.com não mudam).
- **D7. Descrição**: `link.extrair_jobposting` lê a página salva sem ajuste (testado em 31/12).
- **D8. Completar descrições**: com `MAX_DESCRICOES`, o Jobbol entra no Completar e na leitura durante o dia só se já
  houver vaga dele pendente; desligado desde sempre, não há pedido. Desligado depois, as pendentes ainda podem ser
  lidas, como nos outros portais.
