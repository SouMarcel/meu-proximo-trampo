# API do servidor local (dash/servidor.py)

Contrato HTTP que a página da ferramenta (`dash/front/`, o React da branch `frontend-react`; specs 022 e 025)
usa. Tudo aqui foi conferido no código; onde o formato completo mora em outro arquivo, a referência está indicada
(`arquivo.py:linha` no servidor, `src/...` na branch `frontend-react`).

## 1. Regras gerais

**Endereço.** O servidor roda em `http://127.0.0.1:8765` (porta padrão; `--porta` muda). Quando a página
é servida pelo próprio servidor (rota `/`), use caminhos que começam na raiz (`/api/...`). Quando a página vem
de outro servidor deste computador (Live Server em `dash/front/index.html`, Vite etc.), use o endereço absoluto
`http://127.0.0.1:8765`. A página faz assim em `src/services/api.ts` (`getApiBaseUrl`): caminho relativo com a
origem `http://127.0.0.1:8765` ou `http://localhost:8765`, e o endereço absoluto nas outras.

**Origem (CORS).** O servidor só responde a páginas abertas neste computador: origem exatamente
`http://127.0.0.1:<porta>` ou `http://localhost:<porta>` (qualquer porta, só `http`). Para essas origens
ele manda `Access-Control-Allow-Origin` e responde à pré-verificação `OPTIONS` (métodos GET, POST, PUT,
PATCH, DELETE; cabeçalho `Content-Type`). Página em outro domínio (ex.: a prévia hospedada do Figma
Make, `https://...`) é recusada: o navegador não deixa ler as respostas, e as escritas voltam 403.
O cabeçalho `Host` também precisa ser `127.0.0.1` ou `localhost` (senão 421 "host não permitido").

**Formato.** Corpo e resposta em JSON UTF-8 (`application/json; charset=utf-8`). Exceções: `GET /` devolve a
página (`dash/front/index.html`) e os arquivos dela (`/assets/...`), e `/arquivos/...` arquivos (PDF, DOCX, TXT).

**Escritas (POST, PUT, PATCH, DELETE).** Exigem `Content-Type: application/json`, **mesmo sem corpo e
mesmo em DELETE**; sem ele, 403 "pedido recusado". Corpo vazio vale como `{}`. O corpo precisa ser um
objeto JSON. Limite de 1 MB por pedido (15 MB em `POST /api/perfil/material`).

**Erros.** Sempre `{"erro": "mensagem em português"}` com status 4xx/5xx; a mensagem já serve para mostrar à
pessoa. Algumas rotas acrescentam campos (indicados em cada rota). Gerais:

| Status | Quando |
|---|---|
| 400 | dado inválido (a mensagem diz o quê) |
| 403 | "pedido recusado" (origem ou Content-Type) ou ação que só vale no computador da pessoa (ver `pode_alterar`) |
| 404 | "rota não encontrada" ou "vaga não encontrada" |
| 405 | "método não permitido" |
| 409 | conflito de estado (já rodando, sem IA, nada a tentar) |
| 421 | "host não permitido" |
| 500 | "erro interno no servidor do dashboard" (detalhe só na janela do servidor) |

A página trata assim (`src/services/api.ts`, `pedir`): resposta não-ok vira erro com `status`,
`message` = `erro` e `dados` = o JSON inteiro; sem resposta (servidor parado) mostra um aviso fixo e tenta
reconectar sozinho.

**`pode_alterar` (só no computador da pessoa).** Com `--rede`, o servidor também aceita celulares da mesma
rede. Pedidos que não vêm de `127.0.0.1`/`::1` são só leitura em boa parte da API: as rotas marcadas
**[local]** abaixo devolvem 403 ("Só dá para fazer isso no computador onde a ferramenta roda." ou, no
painel IA, "Só dá para mudar a IA no computador onde a ferramenta roda."). Algumas respostas trazem
`pode_alterar: boolean` para a página desligar os botões antes: `/api/ia`, `/api/busca`,
`/api/busca/pendentes`, `/api/curriculo/estado`, `/api/curriculo/catalogo`, `/api/analises-perfil`,
`/api/perfil/estado`. Rotas **sem** essa restrição: leitura de vagas, `PATCH`/`DELETE` de vaga,
`POST /api/vagas`, `POST /api/vagas/link`, `PUT /api/config`, `GET /arquivos/curriculos/...`.

**Acompanhar tarefas longas (polling).** Nada é empurrado pelo servidor; o front atual consulta:

| O quê | Rota | Intervalo | Para quando |
|---|---|---|---|
| Mudanças no banco, IA analisando, Forçar verificar, busca de outra origem | `GET /api/versao` | 4 s (`setInterval`), pulando com a aba escondida; também ao voltar para a aba | sempre |
| Recarregar a lista | `GET /api/vagas` + `GET /api/buscas/ultima` | quando `versao` muda ou o servidor volta | — |
| Busca de vagas | `GET /api/busca` | 2 s | `situacao` fora de `consultando, aguardando_login, descricoes, gravando, cancelando, externa`, a análise parou e passaram 20 s da última ação (ou do fim de uma busca com nota) |
| Descrições pendentes | `GET /api/busca/pendentes` | 2 s | `situacao` deixa de ser `lendo` (aí recarrega as vagas) |
| Currículo, carta e respostas | `GET /api/curriculo/estado` | 2 s | `situacao` fora de `escrevendo, gerando, conferindo` |
| Leitura das contas conectadas | `GET /api/contas` + `GET /api/candidaturas/estado` | 1,5 s, só com o diálogo aberto | `situacao` fora de `lendo, aguardando_login` |

Na abertura, o front chama: `GET /api/vagas`, `GET /api/buscas/ultima`, `GET /api/ia`, `GET /api/config`,
`GET /api/busca`, `GET /api/busca/plano`, `GET /api/curriculo/estado`, `GET /api/perfil/estado` (sem perfil,
abre os primeiros passos uma vez por sessão) e, depois de carregar as vagas, `GET /api/busca/pendentes`.

## 2. Objeto vaga

Vem em `GET /api/vagas` (lista) e em várias respostas como `vaga`. É o documento gravado mais dois campos
calculados (`checklist`, `lembretes_pendentes`, de `banco.com_kit`). Campos ausentes = não informados.
Fontes: banco.py:498-604, vagas.py:719-739, kit.py.

**Identidade e origem**

| Campo | Tipo | Significado |
|---|---|---|
| `id` | string | `^[A-Za-z0-9_.:-]{1,64}$`; vaga manual começa com `m-`, post do LinkedIn com `lip-` |
| `origem` | `"busca"` \| `"link"` \| `"manual"` | busca automática; adicionada pelo link ou com "Vagas Nacionais (decidir depois)" ou "Vagas Internacionais (decidir depois)"; adicionada direto em Aplicações |
| `plataforma` | string | uma de: Indeed, LinkedIn, Gupy, InHire, Catho, Startup Jobs, Nerdin, InfoJobs, Vagas.com, Jobbol, EY, JobGether, FullStack, Remotive, Himalayas, RemoteOK, Jobicy, We Work Remotely, Get on Board, Greenhouse, Lever, Ashby, Outra |
| `outras_plataformas` | string[] | outros portais onde o mesmo anúncio apareceu |
| `formato` | `"post"` | vaga tirada de um post ou texto colado (etiqueta "Post") |
| `busca_id`, `termos`, `grupos` | string, string[], string[] | busca que achou a vaga e os cargos/grupos que a acharam (`grupos` tipo `remoto`, `internacional:<país>`) |
| `encontrada_em`, `criada_em`, `atualizada_em` | data/hora ISO | |

**Anúncio**

| Campo | Tipo | Significado |
|---|---|---|
| `titulo`, `empresa`, `local` | string | |
| `url`, `url_candidatura` | string (http/https) | link da vaga e, se diferente, o da candidatura |
| `ats` | `"greenhouse"` \| `"lever"` \| `"ashby"` | sistema de candidatura reconhecido |
| `publicada_em` | `AAAA-MM-DD` ou null | |
| `descricao` | string (markdown simples, até 20.000) | texto do anúncio — **texto da internet: mostrar como texto** |
| `descricao_pendente` | boolean | o portal limitou os pedidos; a descrição chega depois e só então a vaga ganha nota |
| `salario` (texto), `moeda` (3 letras), `idioma` (2 letras), `tipo` (texto do portal) | | |
| `remoto` | boolean | marcação do portal |
| `modelo_trabalho` | `remoto` \| `hibrido` \| `presencial` \| `nao_informado` | da análise ou da fonte (vale mais que `remoto`) |
| `tipo_emprego` | string[] de `tempo_integral, pj, meio_periodo, estagio, temporario` | |
| `area` | `"nacional"` \| `"internacional"` | aba onde a vaga aparece (sem o campo: o front deduz por `grupos`, `src/utils/formatters.ts` `areaDe`) |
| `pais_vaga` | string | país da vaga internacional |
| `restricao_local` | string | onde a vaga aceita, informado pelo portal |
| `sinais` | string[] | sinais positivos lidos no anúncio (patrocínio de visto, relocation, frases da pessoa) |
| `integridade` | `{veredito: "limpo"\|"atencao", contagens: {invisiveis?, adulteracao?, instrucoes?, alfabetos?, ocultos?, links_ocultos?}, citacoes: [{tipo: instrucao\|alfabetos\|adulteracao\|oculto\|link_oculto, trecho}]}` | filtro de integridade do texto (spec 034): ausente = nada a apontar; `atencao` = o texto parece mirar a IA (selo "Texto suspeito"); até 5 citações de até 120 caracteres; o conteúdo oculto tirado nunca vem |
| `origem_link` | `{tipo: "portal"\|"ats"\|"nao_verificada", dominio, nome?}` | de quem é o domínio do link, nas vagas do Adicionar Vaga (spec 034); `nao_verificada` = selo "Fonte não verificada" |

**Triagem e Aplicações (o que a pessoa decide)**

| Campo | Tipo | Significado |
|---|---|---|
| `triagem` | `pendente` \| `seguir` \| `visitada` \| `fora` | Para decidir / Seguidas / Não seguidas / Fora dos critérios |
| `triada_em` | `AAAA-MM-DD` ou null | |
| `motivo_fora` | string[] | por que furou os filtros |
| `etapa` | `salva` \| `aplicada` \| `entrevista` \| `proposta` \| `encerrada` \| null | colunas de Aplicações: Salva, Aplicação Enviada, Entrevista, Proposta Recebida, Encerrada |
| `etapa_em` | `AAAA-MM-DD` | desde quando está na etapa |
| `resultado` | `nao_aprovado` \| `desisti` \| `cancelada` \| `sem_resposta` \| `contratado` \| null | só com etapa `encerrada` (Não aprovado, Desisti, Vaga cancelada, Sem resposta, Contratado); `sem_resposta` também vem da limpeza (spec 054) |
| `arquivada_em` | ISO ou ausente | vaga arquivada pela limpeza (spec 054): só a ficha curta (ids, links, cargo, empresa, portais, área, datas, triagem, etapa, resultado, aderência, salário, anotação, currículos, documentos, kit), sem descrição nem análise. Fica fora das listas e dos contadores; o funil das Métricas a conta. Desarquiva quando a etapa muda |
| `entrevista_em` | `AAAA-MM-DD` ou null | |
| `anotacao` | string (até 5.000) | anotações da pessoa |
| `email_candidatura`, `assunto_candidatura` | string | vaga que pede o currículo por e-mail |
| `kit` | `{estados: {item: "a_fazer"\|"pronto"\|"nao_se_aplica"}, extras: string[], removidos: string[]}` | o que a pessoa marcou no checklist |
| `lembretes` | `{base: "aplicada:AAAA-MM-DD"\|"entrevista:AAAA-MM-DD", parar: bool, follow1?, follow2?, agradecimento?: "feito"\|"dispensado"}` | |
| `curriculos`, `documentos` | string[], `[{tipo, nome, criado_em}]` | arquivos gerados pela página para a vaga |
| `empresa_excluida` | bool, calculado a cada leitura (não gravado) | a empresa está hoje na lista `empresas_excluir` dos filtros, pela regra da busca (`filtros.empresa_excluida`: sem acento e caixa, por trecho). A caixa "Ocultar empresas excluídas" das Vagas e das Aplicações esconde essas vagas (spec 055) |

Regras do front: a vaga está **em Aplicações** quando `etapa` não é nula e (`origem == "manual"` ou
`triagem == "seguir"`). As listas de vagas mostram as de `origem != "manual"`, separadas por `area`
(aba Vagas Nacionais = nacional, aba Vagas Internacionais = internacional).

**Análise (nota de aderência)**

| Campo | Tipo | Significado |
|---|---|---|
| `analise_status` | `pendente` \| `feita` \| `sem_dados` \| `sem_analise` | esperando a IA / analisada / sem dados para analisar / gravada sem nota |
| `aderencia` | inteiro 0-100 | faixas do front: ≥80 forte, ≥65 boa, ≥50 parcial, abaixo baixa; sem número = "sem nota" |
| `nota_sem_descricao` | boolean | nota provisória, dada sem o texto da vaga; refeita quando a descrição chegar |
| `nota_dados_portal` | boolean | a nota provisória saiu pelos dados do portal (funções, experiência, contrato; spec 057) |
| `funcoes`, `experiencia`, `contrato_portal` | string[], string, string | dados que o portal informa além do texto (JobGether; spec 057); vão no pedido à IA |
| `descricao_colada` | ISO | quando a pessoa colou a descrição no detalhe da vaga (spec 057) |
| `juntada_a` | id | a vaga foi juntada a esta (spec 058): fica só a ficha curta, com `arquivada_em`, fora das listas; a busca continua reconhecendo os ids dela |
| `resumo` | string (até 400) | |
| `encaixe`, `lacunas`, `alertas` | string[] (até 6) | facetas Encaixe, Lacunas, Atenção |
| `senioridade` | string[] de `junior, pleno, senior` | |
| `senioridade_origem` | `declarada` \| `sugerida` | "sugerida" = o anúncio não declara |
| `analise_provedor`, `analise_modelo`, `analisada_em` | string | qual IA deu a nota |
| `autorizacao` | `{valor: patrocina\|nao_precisa\|omisso\|nao_patrocina, frase}` | `frase` = trecho do anúncio |
| `ingles` | `{nivel: nao_pede\|basico\|intermediario\|fluente\|nativo, frase}` | |
| `contratacao` | `[{valor: contractor\|eor\|empregado_brasil\|relocation\|clt\|pj, frase}]` | |
| `fuso` | `{texto, frase}` | |
| `riscos` | `[{tipo: remuneracao\|remoto_hibrido, frase}]` | |
| `pede` | `[{item: curriculo_ingles\|carta\|formulario\|portfolio\|teste\|video, frase}]` | |
| `sistema_candidatura` | string | |
| `requisitos` | `{habilidades: [{nome, tipo: tecnica\|comportamental, exigida}], certificacoes: [{nome, tipo: certificacao\|curso, exigida}], experiencia?: {anos: int\|null, em, frase}, formacao?: {nivel: tecnico\|graduacao\|pos\|mestrado\|doutorado, areas, frase}, idiomas: [{idioma, nivel: basico\|intermediario\|fluente\|nativo, frase}], lido_em, provedor?, modelo?}` | o que o anúncio pede (spec 045), da análise ou do botão Ler os requisitos; ausente = ainda não lido. Experiência não entra como habilidade. requisitos.py |

Rótulos desses códigos: kit.py:14-24 e `src/utils/rotulos.ts`.

**Calculados**

- `checklist`: `[{item, rotulo, origem: vaga|analise|anuncio|pessoa, estado: a_fazer|pronto|nao_se_aplica,
  frase, acao: curriculo|carta|respostas|candidatar|null, extra?, base?: {nome, url, idioma}, falta_base?: "pt"|"en"}]`.
  `base.url` é `/arquivos/curriculo-base/<pt|en>`: o currículo geral (do perfil) mais recente do idioma, sem contar o
  Completo quando há outro (spec 060); sem nenhum, o arquivo marcado antes em Meu perfil. kit.py:156-198.
- `lembretes_pendentes`: no máximo um, `[{tipo: follow1|follow2|agradecimento, rotulo, desde: AAAA-MM-DD, base}]`.
  Follow-up aos 7 e 14 dias em Aplicação Enviada; agradecimento no dia seguinte à entrevista. kit.py:210-234.

Campos internos que o front não usa: `jk`, `ids_relacionados`, `fora_dos_criterios`.

## 3. Rotas por área

Notação: `*` = obrigatório; **[local]** = só no computador da pessoa (403 de outro aparelho).

### 3.1 Vagas e Aplicações

**`GET /api/vagas`** — todas as vagas.
Resposta: `{versao: number, vagas: Vaga[]}`. Tela: Aplicações (quadro e lista), Vagas Nacionais, Vagas Internacionais.

**`GET /api/buscas/ultima`** — a última busca registrada (linha do topo de Vagas Nacionais).
Resposta: `{busca: null | {id, data (ISO), termos: string[], brutas, avaliadas, fora_criterios, com_nota: bool,
fontes, janela_horas, resumo, consultas, excluidas_titulo, ja_vistas, candidatas, fortes, boas, parciais, baixas,
origem, situacao}}` (registros antigos podem não ter todos; vagas.py:778-788).

**`PATCH /api/vagas/{id}`** — muda o que a pessoa decide. Só estes campos (outro = 400 "campo não editável"):

| Campo | Tipo |
|---|---|
| `triagem` | `pendente\|seguir\|visitada\|fora` |
| `etapa` | etapa ou null |
| `resultado` | resultado ou null |
| `etapa_em`, `triada_em`, `entrevista_em` | `AAAA-MM-DD` ou null |
| `anotacao` | string (corta em 5.000) |
| `email_candidatura` (validado), `assunto_candidatura` | string; vazio apaga |
| `kit` | objeto `kit` (até 10 extras) |
| `lembretes` | objeto `lembretes` |

Resposta: `{vaga: Vaga}`. Erros: 400, 404. Combinações que o front manda:
- "Seguir com a vaga": `{triagem: "seguir", etapa: "salva", etapa_em: hoje, triada_em: hoje}`
- "Não seguir" e "Marcar todas como não seguidas" (uma por vez): `{triagem: "visitada", etapa: null, triada_em: hoje}`
- "Voltar para triagem": `{triagem: "pendente", etapa: null, resultado: null, triada_em: null}`
- Mover de coluna (arrastar, menu ⋯, seletor Etapa): `{etapa, etapa_em: hoje}` + `resultado: null` se não for `encerrada`
- Resultado (menu ou seletor): `{resultado}`; Salvar no detalhe: `{anotacao, email_candidatura, assunto_candidatura}`
- Data da entrevista: `{entrevista_em}`; checklist: `{kit}`; lembrete Feito/Dispensar/Parar: `{lembretes}`
O front faz uma escrita por vez por vaga (fila) e troca a vaga local pela devolvida.
O servidor liga o item "Enviar a candidatura" a Aplicações (spec 010, FR-017; `kit.apos_marcar`). Um `{kit}` que passa
`candidatura` a `pronto` com a vaga em `salva` devolve a vaga em `aplicada`, com `etapa_em` de hoje e
`resultado: null`; voltar a `a_fazer` não muda a etapa. Um `{etapa}` para `aplicada`, `entrevista` ou `proposta`
devolve o `kit` com `candidatura: pronto`, a menos que esteja `nao_se_aplica`. Nessas etapas, o item vem `pronto` por
padrão no `checklist`.

**`DELETE /api/vagas/{id}`** — "Remover de Aplicações". Vaga `manual` é apagada; as outras só saem de Aplicações
(viram `triagem: visitada`, `etapa: null`). Antes, apaga da pasta `curriculos/` os currículos, cartas e respostas
gerados para a vaga (spec 061; tudo ou nada) e zera `curriculos`/`documentos` dela. Resposta `{ok: true,
documentos_apagados: string[]}`. Erros: 404; 409 com a mensagem quando um arquivo está aberto em outro programa (a vaga
não é removida).

**`POST /api/vagas/{id}/lixeira`** (spec 066) — a lixeira do cartão. Apaga os documentos gerados (como o `DELETE`; 409
com arquivo aberto) e a análise de reprovação, e a vaga fica arquivada só com o que impede a busca de trazê-la de novo
(ids, links, cargo, empresa, portal e datas): sem anotação, etapa, nota nem descrição, em qualquer tela. Resposta
`{ok: true, documentos_apagados: string[]}`. Antes, uma cópia diária do banco. Relatos, histórias e respostas de
formulário ficam.

**`POST /api/vagas/{id}/analisar`** **[local]** — "Forçar verificar" (Vagas Nacionais e Vagas Internacionais, vaga sem nota ou com
`nota_sem_descricao`, triagem pendente ou fora). Corpo `{}`. Resposta 202 `{verificando: string[], verificando_agora: string|null}`
(a atual primeiro, depois a fila, na ordem dos cliques; spec 056). Um clique é atendido por vez: o seguinte começa quando o anterior termina, com nota, falha ou `aguardando`. Erros: 404; 409 "a vaga já tem nota"; 409 `{erro: "Para dar nota, ligue uma IA", sem_ia: true}`.
O andamento chega por `/api/versao` (`verificando`, `verificando_agora`, `aguardando`, `falhas` e `etapas`: {id: frase do passo atual, para o cartão}). Cada clique vai à IA no próprio pedido; as que voltam de `aguardando` vão em grupos
de até 3, com `FORCAR_PAUSA` (.env, 0 a 60 s, padrão 5) entre dois pedidos e uma nova tentativa quando a IA
falha. A descrição que falta é pedida ao portal na hora do clique (spec 066; constituição VI) ou, com outro clique em andamento, quando ele terminar; sem esperar
pausa, busca ou a espera do portal: um pedido por clique, e a recusa vai para `falhas` sem reiniciar a espera; por 5 minutos depois dela, os cliques que pediriam descrição ao mesmo portal (na fila ou novos) vão para `falhas` sem pedido. A nota
só sai com a descrição (spec 057); portal que não
entrega o texto (JobGether) dá a nota provisória pelos dados do portal (`nota_dados_portal`) ou, sem eles, uma falha
que pede para colar a descrição.

**`PUT /api/vagas/{id}/link-original`** **[local]** — Link do anúncio original (spec 058). Corpo `{url}`. Lido como no
Adicionar Vaga (`fontes/link.py`). Se a vaga do link já está no dashboard, as duas são juntadas na principal (em
Aplicações → com descrição → com nota → a mais antiga): 200 `{juntada: id_da_principal, vaga}`. Senão, a vaga atual
ganha a descrição, `url_candidatura`, o id e a etiqueta do portal do link e entra na fila: 200 `{juntada: null, vaga,
verificando, verificando_agora}`. Link ilegível: 422 `{erro}`.

**`GET /api/repetidas`** **[local]** — a mesma vaga em vários portais (spec 058): `{grupos: [{ids, principal, outras,
etapa_final}]}` (`principal`/`outras`: `{id, titulo, empresa, plataforma, etapa, triagem, aderencia, tem_descricao}`;
`ids[0]` é a principal). A mesma vaga: um id em comum, ou o mesmo cargo com o mesmo nome-base de empresa
(`banco.empresa_base`: sem caixa, acento, pontuação, sufixo societário e "Seja"/"Carreiras"), ou com um nome contido
no outro (5 letras ou mais) entre portais diferentes, encontradas até 60 dias uma da outra.

**`POST /api/repetidas/juntar`** **[local]** — corpo `{grupos: string[][]}` (os `ids` da prévia). Junta os grupos que
ainda batem, depois da cópia do banco (`candidaturas-AAAA-MM-DD-repetidas.db`): a principal ganha etiquetas, ids,
descrição (se não tinha), a etapa mais adiantada, as anotações, os currículos e os documentos. Resposta
`{juntados, vagas, ignorados, backup}`.

**`PUT /api/vagas/{id}/descricao`** **[local]** — Colar a descrição (spec 057). Corpo `{descricao: string}` (50 a 30.000
caracteres). Grava o texto (filtro de integridade, spec 034) e, sem nota definitiva, põe a vaga na fila do Forçar
verificar. Resposta 200 `{vaga, verificando, verificando_agora}`; 400 com a regra; 403 fora deste computador.

### 3.1b Faixa salarial (botão no card de Aplicações e seção na aba Candidatura do detalhe)

Spec 028. A faixa salarial usa só números com fonte. Nada é buscado na internet e nada é estimado pela IA.

**`GET /api/vagas/{id}/salario`** devolve:

```text
{vaga: {id, titulo, empresa, salario (texto), valor: Valor|null},
 moeda,
 parecidas: [Valor + {id, titulo, empresa, plataforma, salario, url, semelhanca}],
 resumo: {n, moeda, minimo, maximo, mediana|null}|null,
 pesquisas: [{texto, fonte, em}],
 links: [{rotulo, url}],
 conversao}
```

Cada campo:
- **`Valor`:** `{min, max, moeda, periodo: "mes"|"ano"|"hora"|"dia"|"semana", mensal_min, mensal_max}`.
- **`parecidas`:** vagas do banco com cargo parecido (semelhança ≥ 0,5), mesma moeda e nível compatível que
  informam salário. Benefícios (VR, VA, auxílio) não contam.
- **`resumo`:** os valores por mês (ano ÷ 12, hora × 220, dia × 22). A mediana só vem com 3 vagas ou mais.
- **`pesquisas`:** o que a pessoa anotou.
- **`links`:** pesquisas para abrir no navegador da pessoa (Glassdoor, salários do Indeed). A ferramenta não lê
  essas páginas, porque o Glassdoor bloqueia acesso automatizado.

| Rota | Corpo | Resposta |
|---|---|---|
| `POST /api/vagas/{id}/salario` | `{texto, fonte}` (até 300 e 120 caracteres) | o mesmo objeto do GET; 400 sem texto ou sem fonte, ou com mais de 20 anotações |
| `DELETE /api/vagas/{id}/salario/{indice}` | — | o mesmo objeto do GET; 400 se a anotação não existe |

A preparação de entrevista (`GET /api/entrevista/{id}`) devolve as anotações em `salario.pesquisas`.

### 3.2 Adicionar vaga (botão Adicionar Vaga)

Fluxo do front: cola o link → `POST /api/vagas/link`. Se for post do LinkedIn ou texto colado, a IA
preenche (`POST /api/vagas/extrair`), a pessoa confere o formulário e só então `POST /api/vagas`.

**`POST /api/vagas/link`** — corpo `{url*: string}` (até 1.000). Respostas:
- 201 (nova) ou 200 (já estava): `{vaga: Vaga, nova: bool, analise_automatica?: bool, empresa?}` — gravada em Vagas Nacionais ou Vagas Internacionais.
  Com link de vaga do Greenhouse, do Lever ou do Ashby, `empresa: {sistema, id, nome, url, acompanhada: bool}`: o front
  oferece "Acompanhar" quando `acompanhada` é falso (spec 031).
- 200 de link de post do LinkedIn ainda não gravado: `{post: {id, url, texto, autor, autor_tipo: "empresa"|"pessoa"|...},
  parcial: {url, plataforma: "LinkedIn", formato: "post", post_id, descricao, empresa?, publicado_por?, area, pais_vaga},
  ia: {disponivel: bool, local: bool, provedor: string, modelo: string}}` — **nada gravado**; o front abre o formulário.
- 422 link que não deu para ler: `{erro, parcial: {url, area, pais_vaga, ...o que deu para ler}}` → formulário pré-preenchido.
  Link do JobGether (`jobgether.com/offer/…`): sempre 422, sem pedido à página (ela recusa a ferramenta), com
  `parcial: {url, plataforma: "JobGether", area, pais_vaga}`; a pessoa completa cargo, empresa e descrição.
  Link da FullStack (`talent.fullstack.com/jobs/<id>`) durante a espera de 24 horas: 422 sem pedido, com
  `parcial: {url, plataforma: "FullStack", area, pais_vaga}`.
- 422 post que não deu para ler: `{erro, sugestao: "colar", parcial: {url, plataforma, formato}}` → caixa "colar texto".
- 400 link inválido.

**`GET /api/empresas`** — `{empresas: [{sistema, id, nome, url}], maximo: 50}`: as empresas acompanhadas (specs 031 e
042). `sistema`: `greenhouse`, `lever`, `ashby`, `teamtailor`, `ey` ou `pagina` (página própria, lida pela IA).

**`POST /api/empresas/reconhecer`** (spec 042) — o botão Adicionar do painel. Corpo `{url*: string}` (até 1.000): a
página de vagas de qualquer empresa. Domínio conhecido (Greenhouse, Lever, Ashby, `*.teamtailor.com`, `careers.ey.com`):
sem pedido; outro domínio: **um** pedido à página (o feed do Teamtailor anunciado faz dela Teamtailor; senão, página
própria). Não grava nada. Resposta 200 `{empresa: {sistema, id, nome, url}, rotulo, ia_necessaria: bool, ia_ligada:
bool}`; `rotulo`: "Greenhouse", "Lever", "Ashby", "Teamtailor", "Site de vagas da EY" ou "Página própria (lida pela
IA)". 400 com a mensagem: portal de vagas ("… é um portal de vagas, não a página de uma empresa: ligue-o em Filtros da
busca → Portais"), link inválido ou página que não abre.

**`POST /api/empresas`** — "Acompanhar". Corpo `{url*: string}` (até 1.000): link da página de vagas ou de uma vaga
(inclusive `embed/job_app?for=…` do Greenhouse). Reconhece como o `reconhecer` (domínio desconhecido: um pedido à
página) e grava só a lista `empresas` do `config.json`. Respostas: 201 `{empresa, nova: true, empresas}`; 200 com
`nova: false` (já estava); 400 portal de vagas, link não reconhecido ou "a lista de empresas está cheia (50); remova
uma no painel Filtros da busca".

**`PUT /api/config`** e as empresas: a empresa com `sistema` (vinda do Adicionar) é conferida sem pedido; link solto de
domínio desconhecido recebe 400 "adicione pelo botão Adicionar do painel". A EY saiu de `fontes` (spec 042): config com
a EY ligada (ou sem `fontes` e com cargos) recebe a EY em `empresas` ao ler e grava assim no próximo salvamento. O front
manda `empresas` no nível de cima; sem essa chave (front antigo), vale
`internacional.empresas`. A lista é gravada sempre em cima.

**`POST /api/vagas/extrair`** **[local]** — a IA tira os campos de um texto livre; nada é gravado.
Corpo `{texto*: string, autor?: string, autor_tipo?: string}`. Resposta `{campos: {titulo, empresa, local, url,
email_candidatura, assunto_candidatura}, parece_vaga: bool, vagas: number, provedor, modelo}`.
Erros: 400 texto vazio; 409 "nenhuma IA configurada"; 502 a IA falhou.

**`POST /api/vagas`** — grava a vaga do formulário.

| Campo | Tipo | Observação |
|---|---|---|
| `titulo*`, `empresa*` | string | 400 sem eles |
| `plataforma` | string da lista | outra vira "Outra" |
| `url` | http/https | link de vaga do JobGether: a vaga fica com o id da busca (`jobgether-…`) e, se já existe, volta a que existe (200, `nova: false`) |
| `local`, `descricao` (até 20.000) | string | |
| `etapa` | `"relatorio"` ou uma etapa | `relatorio` = vai para Vagas Nacionais ou Vagas Internacionais (`origem: link`); etapa = direto em Aplicações (`origem: manual`); padrão `salva` |
| `area`, `pais_vaga` | `nacional\|internacional`, string | |
| `email_candidatura`, `assunto_candidatura` | string | e-mail validado |
| `formato`, `post_id`, `publicado_por` | `"post"`, `lip-…`, string | só de post |

Resposta 201 `{vaga, nova: true, analise_automatica: bool}` ou 200 `{vaga, nova: false}` (post ou vaga
repetida: devolve a que já existe). A vaga pode cair direto em `triagem: fora` (o front avisa o motivo).

### 3.3 Busca e descrições pendentes (Vagas Nacionais: Buscar vagas, Completar descrições)

**`GET /api/busca/plano`** — o que o diálogo de confirmação da busca mostra.
`{filtros_ok, perfil_ok, consultas, portais: string[], cargos: string[], janela_horas, resumo, estimativa_min,
ia: {ligada, nome, modelo, cobranca: "uso"|"assinatura"|"gratuito"|""}, ultima: {origem, situacao, inicio, fim}|null,
proxima_em: ISO|null (antes disso não dá para buscar), recente: bool (última há menos de 6 h),
espera: [{portal, ate, motivo}] (portal em espera depois de bloqueio), so_espera: bool, aviso_cargos, aviso_pausa,
aviso_login: string|null}`. `aviso_login` (spec 041): portal com login ligado e sem conexão, que fica de fora desta
busca ("conecte em Filtros da busca → Portais com login"); `portais` e `consultas` já o deixam de fora.

**`POST /api/busca`** **[local]** — "Buscar agora". Corpo `{sem_nota?: bool, confirmar_recente?: bool,
confirmar_espera?: bool}`. Resposta 202 = estado (abaixo) + `pode_alterar: true`. Erros: 400 sem cargos;
409 `{erro, precisa_confirmar: bool, estado}` (busca rodando, intervalo mínimo de 30 min, busca recente ou portal
em espera sem confirmar).

**`GET /api/busca`** — andamento. `{situacao, origem: "pagina"|"agendada"|"retomada"|"terminal"|...,
retomada?: {nome, portal}, inicio, fim, com_nota, feitas, total,
encontradas, consulta: {portal, cargo, grupo}|null, descricoes: {lidas, total}|null, erros: string[],
login: {portal, rotulo, ate: ISO}|null, mensagem, resumo: null|{brutas, novas, fora_criterios, ja_vistas, excluidas_titulo, fora_da_janela, busca_id,
com_nota, pendentes, completadas, bloqueados: string[], retomada_as: ISO|null}, analise: {rodando, faltam, erro: {motivo, em}|null}, pode_alterar}`.
`situacao`: `ociosa`, `consultando`, `aguardando_login`, `descricoes`, `gravando`, `cancelando`, `concluida`,
`cancelada`, `falha`, `interrompida`, `externa` (busca do terminal ou do chat). buscador.py:97-113, 200-203, 251-256.
`aguardando_login` (spec 041): o login de um portal com login caiu; a janela da ferramenta veio para a frente e a busca
espera a pessoa entrar até `login.ate` (3 minutos). A página mostra "Aguardando login no {rotulo}: entre na janela da
ferramenta (faltam N s)"; Cancelar interrompe a espera.

**`DELETE /api/busca`** **[local]** — "Cancelar" (termina a consulta atual e não grava nada). Resposta = estado + `pode_alterar`.

**`POST /api/busca/analisar`** **[local]** — "Tentar a nota de novo". Corpo `{}`. Resposta `{analise: {rodando, faltam, erro}}`.

**`GET /api/busca/pendentes`** — descrições pendentes. `{situacao: "parada"|"lendo"|"pronta"|"erro", lidas,
total, inicio, completadas, restantes, erros, fim, mensagem, pendentes: number, espera: [{portal, ate, motivo}],
pode_alterar}` (campos conforme a situação; buscador.py:283-319).

**`POST /api/busca/pendentes`** **[local]** — "Completar descrições" (lê só as descrições, sem buscar vagas).
Resposta 202 `{situacao: "lendo", lidas, total, inicio}`. Erro 409 (busca rodando ou portal em espera).

### 3.3b Agendamento e retomada (Buscar vagas → Agendamento; quadro abaixo de Buscar vagas; spec 064)

Um relógio no servidor (`dash/agendador.py`, a cada 30 s) roda a busca agendada pela mesma busca da página, com
`origem: "agendada"` (sem as confirmações do botão, sem os portais com login), e as retomadas com `origem:
"retomada"` (só o portal e só as consultas que faltaram, mais as descrições pendentes dele). Regras em
`agendamento.py`; arquivos em `.cache/agendamento.json`, `.cache/retomadas.json` e `.cache/buscas-historico.json`.

**`GET /api/agendamento`** — `{agendamento: {ligado, horario: "HH:MM", continuar}, proxima: ISO|null, hoje:
{situacao: "rodou"|"pulada"|"perdida"|"falha"|"devida"|"rodando", em, motivo}|null, retomadas: [{nome, portal,
proxima, em_espera_ate, consultas, descricoes, tentativas, criada_em, origem_busca}], historico: [{tipo:
"agendada"|"retomada", situacao, portal?, em, motivo?}] (até 10), aviso_login: string|null, pode_alterar}`.

**`PUT /api/agendamento`** **[local]** — corpo `{ligado?, horario?, continuar?}` (ausente fica como está). Responde
como o GET; 400 `{erro: "horário inválido: use HH:MM"}`. Desmarcar `continuar` apaga as retomadas. O Salvar filtros
não mexe na chave `agendamento` do `config.json`.

**`DELETE /api/agendamento/retomadas/<nome>`** **[local]** — cancela a retomada do portal (`linkedin`, `infojobs`…).
Responde como o GET; 404 sem retomada.

### 3.4 Configuração da busca (Filtros da busca, Filtros da busca internacional)

O painel Filtros da busca tem quatro abas (spec 043), num formulário só, gravado de uma vez pelo `PUT`:
- **Geral**: `termos`, `localidade`, `modelos`, `janela_horas`, `tipos_emprego`, `senioridades`, `moedas_aceitas` e
  `idiomas_aceitos`;
- **Portais**: `fontes`, com `opcoes.fontes_nac`, `opcoes.fontes_login` e `opcoes.portais_a_mapear`;
- **Portais internacionais**: `internacional.fontes`, com `opcoes.fontes_int`;
- **Empresas acompanhadas/excluídas**: `empresas` e `empresas_excluir`;
- **Limpeza** (spec 054; desde a spec 064, aba do diálogo Buscar vagas, não dos filtros): `limpeza`, com rotas próprias (§3.4b). O `GET /api/config` a traz em `filtros`, mas o
  `PUT /api/config` a ignora: só o `PUT /api/limpeza` grava os critérios.

O resto de `internacional` fica no painel Filtros da busca internacional.

**`GET /api/config`** — `{filtros, consultas: number, opcoes, existe: bool}` (`existe: false` = ainda sem
cargos; o front mostra o aviso de primeira vez).
- `filtros`: `{termos: string[] (cargo entre aspas = frase exata), localidade: {pais, estado, cidade, raio_km},
  modelos: {remoto, hibrido, presencial: bool}, internacional: {ativo, paises, termos, regioes, salario_min_anual_usd,
  fuso_horas, contratacao, aceita_mudar, paises_mudanca, passaporte, autorizacao_trabalho, precisa_sponsor, fontes,
  frases_restricao, frases_positivas}, empresas: [{sistema, id, nome, url}] (até 50; nas duas áreas, spec 031),
  idiomas_aceitos, janela_horas,
  tipos_emprego, senioridades, moedas_aceitas, empresas_excluir, fontes: string[] (indeed, gupy, nerdin, infojobs,
  vagascom, jobbol, linkedin,
  startupjobs, jobgether, fullstack e o portal com login mygreenhouse)}` (filtros.py:231-273). O `PUT` recusa a lista
  só com portal com login ("marque pelo menos um portal" conta só os de busca pública).
- `opcoes`: `{paises, modelos, tipos_emprego, senioridades, moedas, moeda_do_pais, janelas (chaves "24","72","168",
  "360","720"), raios_km, idiomas, regioes, contratacao, fontes_int: [{nome, rotulo, termos}], fontes_nac:
  [{nome, rotulo, termos, precisa}], fontes_login: [{nome, rotulo, termos, aviso_risco, aviso_login}],
  portais_a_mapear: [{nome, situacao: "em_estudo"|"nao_deu", motivo}]}` (filtros.opcoes).
  - `fontes_login` (spec 041): os portais com login, na seção "Portais com login" da aba Portais. A página pede a
    confirmação de `aviso_risco` antes de pôr o portal em `fontes`.
  - `portais_a_mapear` (spec 043): a lista fixa da ferramenta (`filtros.PORTAIS_A_MAPEAR`), só para leitura, no bloco
    "Próximos a mapear" da aba Portais. `motivo` vem só quando `nao_deu`. Sem o campo (servidor antigo) ou com a
    lista vazia, o bloco não aparece.
  - Regiões (spec 047):
    - `regioes`: os códigos de Regiões aceitas: `pais` (Seu país), `america_norte`, `america_central`, `america_sul`,
      `latam`, `americas`, `ue`, `europa`, `asia`, `oceania`, `africa`. O `PUT` aceita os antigos `brasil` (vira
      `pais`) e `mundo` (sai); a vaga aberta ao mundo todo sempre passa.
    - `regioes_lugar`: as regiões que `internacional.paises`, `paises_mudanca` e `autorizacao_trabalho` aceitam, além
      dos países, como nomes em português ("União Europeia", "Oceania"…).
    - `fontes_regiao`: os portais que procuram por região (hoje, `linkedin`). Com uma região em países de interesse e
      nenhum deles ligado, o painel avisa; o Indeed só procura nos países marcados um a um.
    - Sem esses campos (servidor antigo), o painel não mostra as regiões nos campos de país.

**`PUT /api/config`** — grava os filtros. Corpo = o objeto `filtros` inteiro. Resposta `{filtros, consultas,
opcoes}`. Erro 400 com a regra que falhou (ex.: "informe pelo menos um cargo", "para híbrido ou presencial,
informe a cidade"; nome fora dos países e regiões: "<campo>: país ou região desconhecido: X"; filtros.py, validar). Também usado por "Gravar filtros" nos primeiros passos.

### 3.4b Limpeza de vagas antigas (Buscar vagas → Limpeza; spec 054; até a spec 064, nos Filtros da busca)

Critérios por grupo, no `config.json` (`limpeza`; padrão: os quatro ligados, 30 dias):
`{fora: {ligado, dias}, pendente: {ligado, dias, nota_abaixo_de: 1-100|null}, dispensadas: {ligado, dias, resultados:
["nao_aprovado"|"desisti"|"cancelada"|"sem_resposta"|"sem_resultado"]}, sem_resposta: {ligado, dias}}` (`dias` de 1 a 365).

| Grupo | Vagas | Dias contados desde | Ação |
|---|---|---|---|
| `fora` | triagem `fora`, sem etapa | `triada_em` (senão `encontrada_em`) | arquivar |
| `pendente` | triagem `pendente`, sem etapa; com `nota_abaixo_de`, só `aderencia` menor | `encontrada_em` | arquivar |
| `dispensadas` | triagem `visitada` sem etapa, ou `encerrada` com o resultado na lista (`sem_resultado` = sem resultado) | `triada_em` / `etapa_em` | arquivar |
| `sem_resposta` | etapa `aplicada` | `etapa_em` | passa para `encerrada`, resultado `sem_resposta` (não arquiva) |

Nunca entram: vaga já arquivada, `origem: manual`, etapa `salva`/`entrevista`/`proposta`, resultado `contratado`.
`atualizada_em` nunca conta. A vaga com `curriculos`, `documentos` ou `anotacao` vem com `destaques` (motivos).

**`GET /api/limpeza`** — `{criterios, automatica: {ligada, dias}, arquivadas: number, tamanho_kb: number}`.

**`GET /api/agendamento`** (spec 066, campos novos) — `completar: bool`; `leituras: {pendentes, ultima, proxima,
lidas_hoje, espera: [{portal, ate, motivo}]}`; `limpeza_automatica: {ligada, dias, ultima: {em, removidas,
nao_removidas}|null, proxima}`. O `PUT /api/agendamento` aceita `completar`. Nas vagas, `leitura_tentativas` (3 ou
mais: pedir para colar a descrição) e `fora_do_ar_em` (anúncio fora do ar).

**`PUT /api/limpeza/automatica`** (spec 066; só neste computador, 403 fora) — corpo `{ligada?, dias?, confirmar?}`;
`dias` (1 a 365) é a idade a partir da qual a vaga fora do funil de Aplicações é removida, uma vez por semana. Ligar, ou
mudar `dias` com ela ligada, sem `confirmar: true` responde 409 `{erro, previa: {total, com_documentos,
com_anotacao}}` e não grava. Desligar não pede confirmação. Resposta 200: o mesmo do `GET /api/limpeza`.

**`PUT /api/limpeza`** — corpo `{criterios}`; grava só a chave `limpeza` (não depende dos outros filtros). Resposta
igual ao `GET`; 400 com a regra que falhou (ex.: "prazo de Fora dos critérios deve ficar entre 1 e 365").

**`GET /api/limpeza/previa`** — com os critérios gravados, sem gravar nada: `{grupos: {fora|pendente|dispensadas|
sem_resposta: {acao: "arquivar"|"encerrar", ligado, dias, vagas: [{id, titulo, empresa, plataforma, dias,
destaques: string[]}]}}, total, destacadas, arquivadas, tamanho_kb}`; vagas da mais parada para a menos parada.
A página mostra as destacadas desmarcadas.

**`POST /api/limpeza/aplicar`** — corpo `{ids: string[]}` (1 a 2000). Refaz a conta e só aplica nos ids que ainda
estão num grupo (a destacada pedida entra). Antes, uma cópia em `dash/dados/backup/candidaturas-AAAA-MM-DD-limpeza.db`;
depois, o banco é compactado. Arquivar apaga os documentos gerados da vaga (spec 061) e a ficha guarda
`documentos_apagados: {curriculo?, carta?, respostas?, em}`; a vaga cujo arquivo está aberto não é arquivada. Resposta
`{arquivadas, encerradas, ignoradas: string[], nao_arquivadas: [{id, motivo}], antes_kb, depois_kb, backup}`.

### 3.5 IA (botão IA)

A chave nunca volta para a página: só se existe, os 4 últimos caracteres e a origem.

**`GET /api/ia`** — `{escolha: {provedor, modelo, url_base, reservas?: [{provedor, modelo, url_base}]}|null, efetiva: string (id do provedor), modelo_efetivo,
cobranca_efetiva: "uso"|"assinatura"|"gratuito"|"" (a da escolha; "gratuito" = openrouter/free ou modelo :free do OpenRouter),
url_efetiva, provedores: [{id, nome, precisa_chave, aceita_chave, cobranca: "uso"|"assinatura"|"", modelo_padrao,
url_padrao, onde_obter_chave, dica}], chaves: {id: {cadastrada, final (4 últimos ou ""), origem: "arquivo"|"ambiente"|null}},
claude_instalado, pode_alterar, disponivel: bool (IA pronta para uso), ultimo_erro, sequencia, alerta}`.
- `sequencia` (spec 032): `[{provedor, nome, modelo, url_base, gratuito, chave_ok, principal: bool, situacao: {ok, em
  ("AAAA-MM-DDTHH:MM"), motivo}|null}]`, a principal e as reservas, com a última tentativa de cada uma (gravada em
  `.cache/ia-estado.json`, sem chave nem pedido).
- `alerta`: `{nome, modelo, motivo, em, em_uso: {nome, modelo}|null}` quando a última tentativa com a principal falhou;
  senão `null`. `em_uso` (emenda de 2026-11-02) é a primeira reserva que respondeu depois dessa falha. O mesmo vem em
  `GET /api/versao` → `ia_alerta`, para o botão IA, que mostra "IA (reserva): nome · modelo" enquanto a reserva
  responde.

Reserva: sem escolha explícita, toda chamada à IA tenta a principal e, se ela falhar por motivo do provedor (5xx, 429,
sem crédito, chave recusada, modelo inexistente, tempo esgotado, sem conexão, falta de chave), a próxima reserva, sem
nova tentativa na que falhou. Com mais de uma falhando, o erro lista cada uma: "nenhuma IA respondeu: {nome}: {motivo};
…". Quando a resposta vem de uma reserva, o documento gravado leva `ia: {provedor, modelo, reserva: true, aviso}`, e a
candidatura assistida traz o aviso em `aviso_ia`.
Ids: `claude_code, anthropic, openai, openrouter, groq, deepseek, gemini, compativel, nenhum`.

**`PUT /api/ia`** **[local]** — "Salvar". Corpo `{provedor*, modelo?, url_base? (obrigatório em compativel),
chave?, reservas?: [{provedor*, modelo?, url_base?, chave?}]}`. Resposta = o mesmo de `GET /api/ia`.
- `reservas`: até 3, sem repetir a principal nem outra, sem "nenhum".
- A `chave` de cada reserva vai para o `.env`, nunca para o `config.json`.
- Sem `reservas`, a lista gravada fica como está; `reservas: []` apaga a lista.
- Erro 400 com a regra ("no máximo 3 reservas", "reserva repetida: …", "Sem IA não pode ser reserva").

**`POST /api/ia/testar`** **[local]** — "Testar conexão" (a chave passada não é gravada). Corpo de uma IA só
(`{provedor, modelo?, url_base?, chave?}`); "Testar a sequência" chama uma vez para cada. Resposta `{ok: bool,
mensagem}`, e a situação daquela IA é gravada.

**`DELETE /api/ia/chave/{provedor}`** **[local]** — "Remover" a chave do `.env`. Resposta = estado de `GET /api/ia`
+ `aviso?` (chave definida nas variáveis do sistema). Erro 404 "provedor sem chave".

### 3.6 Perfil (botão Meu perfil / Primeiros passos)

Etapas: `ia, materiais, rascunho, conflitos, anamnese, diagnostico, revisao, filtros, concluido`. Nada é
gravado no `perfil.md` sem a confirmação da pessoa (`PUT /api/perfil`).

**`GET /api/perfil/estado`** — `{existe_perfil, perfil_do_curriculo: {arquivo, data}|null, etapa, materiais:
[{id, tipo: curriculo_pdf|curriculo_docx|linkedin_pdf|linkedin_zip|texto|documento_pdf|documento_docx, nome, avisos,
trecho (600), tem_texto, arquivo, area: linkedin|curriculo|documento, sugestao: {area, motivo}|null, ocr}], rascunho: null|{objetivo, resumo, formacao, certificacoes, habilidades, idiomas: [{texto, fonte}],
experiencias: [{cargo, empresa, inicio, fim, itens, fonte}], conflitos: [{campo, opcoes: [{valor, nota, fonte}], escolha}],
origem: "ia"|"sem_ia", gerado_em, gravado_em?}, respostas: {id: valor}, contato: {email?, telefone?, linkedin?},
contatos_achados: {emails, telefones, linkedin}, perguntas: [{id, tipo: texto|lista|multi|opcoes|sim_nao, texto,
opcoes?: [{valor, rotulo}], condicao?, idiomas?, niveis?, linhas?}], ia_disponivel, ocr_disponivel, pode_alterar}`
(primeiros_passos.py: `estado_para_pagina`, `PERGUNTAS`, `perguntas_para`).

**Pergunta de idiomas** (spec 036). Ela continua `tipo: "lista"`; a página que não conhece os campos novos mostra a
caixa de texto "um por linha". Campos novos:
- `idiomas`: `["Inglês", "Português (BR)", "Francês", "Alemão", "Espanhol"]`; a opção "Outro" é da página.
- `niveis`: `[{valor: "A1"…"C2"|"Nativo", rotulo: "B2 (Intermediário superior)"|"Nativo", descricao}]`.
- `linhas`: `[{idioma (um dos idiomas ou "Outro"), outro, nivel ("" = a pessoa escolhe), original}]`. Vêm das
  respostas já dadas ou, sem resposta, dos idiomas do rascunho. O nível só é reconhecido pela sigla do CEFR ou por
  "nativo"; fora isso, vem vazio, com o texto em `original`.

A resposta continua uma lista de textos, `"{idioma} — {rotulo}"` (ex.: `Inglês — B2 (Intermediário superior)`).
Na montagem do perfil:
- a resposta substitui a linha do rascunho do mesmo idioma;
- "Inglês (nível declarado)" só entra se a lista não tiver o inglês com nível.

A pergunta `ingles` ("Qual o seu nível de inglês?") saiu; a resposta antiga continua aceita.

| Rota | Corpo | Resposta | Botão |
|---|---|---|---|
| `PUT /api/perfil/progresso` [local] | `{etapa?, respostas?: {id: valor\|null}, escolhas?: {"<n>": opção}, contato?}` | estado | trocar de passo, responder/pular pergunta, escolher conflito, contato |
| `DELETE /api/perfil/progresso` [local] | — | estado | Recomeçar / Atualizar o perfil (apaga só o progresso) |
| `POST /api/perfil/material` [local] | `{nome, base64, area?: linkedin\|curriculo\|documento}` (PDF, DOCX, ZIP até 10 MB; a área decide o tipo e os formatos aceitos; sem ela, a ferramenta adivinha) ou `{nome, texto}` (sempre currículo) | 201 `{material, estado}` | envio de cada área, Adicionar texto |
| `PUT /api/perfil/material/{id}` [local] | `{area*}` | `{estado, aviso: string\|null}` (aviso quando o arquivo era o Seu currículo e a marcação saiu) | Mover para; botão do aviso de área trocada |
| `POST /api/perfil/material/{id}/ocr` [local] | `{}` | `{material, estado}` | OCR (PDF sem texto; OCR do Windows) |
| `DELETE /api/perfil/material/{id}` [local] | — | estado | Remover material |
| `POST /api/perfil/rascunho` [local] | `{sem_ia?: bool}` | estado (com `rascunho`; as escolhas do rascunho anterior com o mesmo campo e o mesmo valor já vêm marcadas, spec 065) | Gerar rascunho com IA / Montar sem IA / Refazer o rascunho (com IA, até minutos) |
| `POST /api/perfil/previa` [local] | `{markdown?}` | `{markdown, diagnostico: [{tipo: falta\|fraco\|info, mensagem, pergunta, ir}], textos: [{nome, texto}], diferencas: [{tipo: "+"\|"-", texto}]\|null, conflitos_pendentes, perfil_versao: string\|null, aviso: {rascunho_em: string\|null, perfil_em, sairiam: string[], pode_refazer}\|null}` | Diagnóstico, Revisão, "Ver o que muda" |
| `PUT /api/perfil` [local] | `{markdown*, perfil_versao?, confirmar_substituir?}` | `{gravado: caminho, anterior: caminho\|null}`; 409 quando `perfil_versao` não é a do perfil gravado, ou quando há `aviso` (rascunho antigo ou itens que sairiam) e `confirmar_substituir` não é `true` (spec 065, FR-013) | Gravar perfil / Confirmar e gravar (a versão anterior é guardada) |
| `GET /api/perfil/filtros-propostos` | — | `{filtros, mudancas: [{campo, atual, proposto}], avisos, sugestao_en}` | passo Filtros |
| `POST /api/perfil/filtros-propostos` [local] | `{sugerir_en: true}` | idem, com cargos em inglês sugeridos pela IA | Sugerir os cargos em inglês |

Erros: 400 com a mensagem (ex.: conflito sem escolha no texto, arquivo .doc, IA sem resposta).

**Conflitos e aviso da Revisão** (spec 065). Em cada opção de conflito, `valor` é o que entra no perfil e `nota` (até 200
caracteres, `""` quando a IA não manda) é a explicação, só para a tela. `gerado_em` é quando o rascunho foi montado e
`gravado_em`, quando o próprio assistente o gravou no perfil. Na prévia, `aviso` vem quando há perfil gravado, o rascunho
é da IA e (a) a mais nova das duas datas é anterior à última mudança do `perfil.md` ou (b) o rascunho não tem data e
algum item sairia. `sairiam` são as linhas do perfil atual que começam com `- ` ou `#` e não estão no texto que seria
gravado (até 60; com `markdown`, sobre o texto editado). `perfil_versao` é a impressão (SHA-256, 16 hex) do perfil
gravado; o `PUT /api/perfil` com ela diferente responde 409 "O perfil mudou depois que você abriu a Revisão. Veja de
novo o que muda antes de gravar." Sem o campo, grava como antes.

**Já tem currículo ("Usar este currículo e ir para as vagas")**

| Rota | Corpo | Resposta |
|---|---|---|
| `GET /api/perfil/curriculos` [local] | — | `{curriculos: [{arquivo, nome, idioma: "pt"\|"en"\|null, data}], curriculo_base: {pt, en: caminho\|null}, existe_perfil}` |
| `POST /api/perfil/do-curriculo` [local] | `{arquivo}` ou `{material_id}` | proposta, **não grava**: `{arquivo, nome, texto, idioma, avisos, perfil, dados: {..., origem?}, edicao: {cargos, cargos_en, cidade, estado, modelos}, filtros\|null, mudancas, existe_perfil, curriculo_base, ja_marcado}` (curriculo_base.py:291-305) |
| `GET /api/perfil/relatos` [local] | — | `{relatos: [{id, pergunta, relato, resposta, vaga: {id, titulo, empresa}\|null, em, no_perfil}]}`: os relatos da pessoa (spec 035), mais recentes primeiro; valem como fato junto do perfil |
| `PUT /api/perfil/relatos/{id}` [local] | `{relato}` | `{relatos}`; 400 relato vazio ou inexistente |
| `DELETE /api/perfil/relatos/{id}` [local] | — | `{relatos}`; 400 inexistente |
| `POST /api/perfil/relatos/{id}/perfil` [local] | — | `{relatos, anterior}`: acrescenta o relato cru à seção "Relatos" do perfil.md (a versão anterior fica em `anexos/perfis-anteriores/`) e o marca `no_perfil`; 400 sem perfil. Rota antiga: a página não usa mais (spec 060: os relatos entram pelo Incorporar, `/api/perfil/revisao`) |
| `POST /api/perfil/do-curriculo/confirmar` [local] | `{arquivo*, idioma, manter_perfil: bool, marcar_base: bool, perfil (markdown, se não mantém), edicao?: {cargos, cargos_en, cidade, estado, modelos: string[]}}` | `{perfil, anterior, filtros, curriculo_base}` |
| `PUT /api/curriculo-base` [local] | `{idioma*: "pt"\|"en", arquivo: caminho\|null}` | `{curriculo_base: {pt, en}}` — marca/desmarca "Seu currículo". Rota antiga: a página não usa mais (spec 060); o marcado só vale como reserva sem currículo geral |

### 3.7 Análises do perfil (Meu perfil → Análises; todas só no clique)

**`GET /api/analises-perfil`** — `{salvas: {lacunas?, plano?, cargos?, marcas?: {linkedin_en}}, prontidao: [{item, rotulo,
situacao: pronto|falta|nao_informado, origem, detalhe, acao: perfil|filtros_int|curriculo|marcar}], ia: bool,
existe_perfil, pode_alterar}`. Cada análise salva traz `data` (ISO).

| Rota [local] | Corpo | Resposta | Botão |
|---|---|---|---|
| `POST /api/analises-perfil/lacunas` | `{visao: "todas"\|"seguidas"}` | `{visao, vagas, itens: [{rotulo, termos, exemplo, variacoes, peso, parte (0-1), nivel: critica\|alta\|media, vagas, exemplos: [{id, titulo, empresa}]}], data}`; com poucas vagas `{visao, vagas, faltam, itens: []}` (não salva) | Analisar as vagas (sem IA) |
| `POST /api/analises-perfil/plano` | `{}` | `{itens: [{lacuna, passos: string[], semanas}], ia: {provedor, modelo}, data}` | Plano de estudo (IA) |
| `POST /api/analises-perfil/cargos` | `{}` | `{itens: [{titulo, titulo_en, tipo: lateral\|degrau\|vizinho, evidencia, lacuna, conferir: bool}], avisos, ia, data}` | Sugerir cargos (IA) |
| `POST /api/analises-perfil/cargos/filtros` | `{cargos*: [{titulo, titulo_en}], confirmar?: bool}` | `{filtros, mudancas, gravado: bool}`; sem `confirmar` é só a proposta | Levar os marcados para os filtros / Confirmar e gravar nos filtros |
| `PUT /api/analises-perfil/marcas` | `{linkedin_en: bool}` | `{marcas}` | "Meu LinkedIn tem a versão em inglês" |

Erros: 400 com a mensagem (ex.: sem IA, sem perfil, IA fora do formato).

### 3.7b O que as vagas pedem (Métricas & Funil; spec 045)

**`GET /api/requisitos?vagas=aplicacoes|todas&area=todas|nacional|internacional`** — o resumo da seleção (valor
inválido volta ao padrão): `{selecao, contagem: {selecao, com_requisitos, a_ler, sem_texto, sem_analise}, poucas,
habilidades: {base, tecnicas, comportamentais}, certificacoes: {base, itens}, experiencia: {base, destaque, faixas},
formacao: {base, niveis, areas}, idiomas: {base, itens}, senioridade, modelo, contratacao, suas: {existe_perfil,
tem_secao, habilidades, certificacoes, aparecem, total}, leitura: {rodando, lidas, total, parada, erro, selecao},
ia: {ligada, nome}}`. Cada item traz `vagas`, `ids` (as vagas que o pedem) e, nas listas de habilidades e
certificações, `exigida`, `parte` e `perfil: habilidade|certificacao|citada|nao`. Formato completo:
`specs/045-requisitos-vagas/data-model.md`.

| Rota [local] | Corpo | Resposta | Botão |
|---|---|---|---|
| `POST /api/requisitos/ler` | `{vagas, area}` | 202 `{leitura}` quando começa; 200 `{leitura}` já rodando ou sem vagas a ler (`total: 0`); 409 sem IA | Ler os requisitos das N vagas desta seleção |
| `POST /api/requisitos/parar` | `{}` | `{leitura}` com `parada: true` (o lote em andamento termina) | Parar |

A leitura grava só `requisitos` (a nota, a análise, a triagem e a etapa não mudam). No terminal, o mesmo resumo:
`PY dash/requisitos.py resumo`.

### 3.8 Currículo (detalhe da vaga → Currículos para esta vaga; Meu perfil → Currículo base)

Uma geração por vez no servidor (currículo, carta ou respostas dividem a mesma fila).

**`GET /api/curriculo/catalogo?vaga={id}`** (sem `vaga` = currículo base) — o diálogo "Gerar currículo".
`{tecnicas: {ats|foco|xyz|resultado_primeiro|competencias_primeiro|paginas_obrigatorio: {nome, padrao, explicacao}}, escolhas:
{paginas|formato|estilo: {nome, padrao, opcoes: {valor: rótulo}}}, sugestao: {<técnica>: bool, paginas, formato,
estilo, motivo}, ia: {ligada, nome, modelo, cobranca: "uso"|"assinatura"|"gratuito"|""}, perfil_ok, pode_alterar}`. Erro 404 vaga não encontrada.
Opções: `paginas` 0|1|2|3|4|5 (0 = Completo, sem limite; só sem `vaga`; 1 a 5 = "Até N páginas", cada um com o
seu orçamento de conteúdo no pedido à IA, spec 052); `formato` br|us|eu; `estilo` padrao|compacto|executivo
(curriculo.py:62-90). `paginas_obrigatorio` (spec 051): passou do limite, a IA encurta (até 2 tentativas). A página
mostra essa caixa na área Páginas, e não entre as técnicas, e a envia `false` com Completo (spec 052).

**`POST /api/curriculo`** **[local]** — "Gerar". Corpo `{vaga_id: string|null, tecnicas: {ats, foco, xyz,
resultado_primeiro, competencias_primeiro, paginas_obrigatorio: bool, paginas: number, formato, estilo}}`. Resposta
202 = estado. Erros: 400 (sem IA, sem perfil, técnica inválida, `paginas: 0` com vaga); 409 `{erro, estado}` (outra
geração rodando).

**`POST /api/curriculo/tentar`** **[local]** — "Tentar de novo" o último pedido que falhou. Corpo `{}`. 202 = estado; 409 sem falha.

**`GET /api/curriculo/estado`** — `{situacao: ociosa|escrevendo|gerando|encurtando|conferindo|pronto|falha, tipo: curriculo|carta|respostas,
alvo: {vaga_id, titulo, empresa} | {base: true}, tecnicas?, inicio, fim, nome, mensagem, veredito: ok|conferir|bloquear,
pronto: bool, pode_tentar: bool, etapa_texto, pode_alterar}` (gerador.py:64-69, 104-106).

**`GET /api/curriculo/lista?vaga={id}`** ou **`?base=1`** — `{curriculos: [meta]}`, mais recentes primeiro; com
`base=1`, também `perfil_mais_novo: bool` (o perfil.md mudou depois do currículo do perfil mais recente; spec 060). Meta:
`{nome, alvo, tecnicas, arquivos: {json, docx, pdf|null}, disponivel: {pdf, docx, json: bool}, paginas|null, acima_do_limite,
sugestoes_corte, conferencia: {veredito, fatos: [{nivel, mensagem, valor?, trecho?}], ats: [...], requisitos: [{situacao,
texto}], cobertura: {achadas, total, faltando}|null}, pronto, ia, criado_em, reprovacao?: true, encurtado?: {de, para,
tentativas}}` (curriculo_ia.py; conferir.py:380-387). Acima do limite no fim, `conferencia.ats` ganha um ponto
`{nivel: "conferir", trecho: "N páginas", mensagem}` e o veredito "ok" vira "conferir" (spec 051). Com `paginas: 0`,
`acima_do_limite` é sempre false.
Spec 053, todos no nível "conferir" (a página já mostra `fatos` e `ats` numa lista só): `conferencia.ats` ganha
`{tipo: "contato", mensagem}` quando o contato não tem e-mail e, no formato `br`, quando não tem telefone;
`conferencia.fatos` ganha `{tipo: "tarefa", valor: "N de M", mensagem}` quando há itens das experiências só de tarefa
(sem número nem marca de efeito, ou começando por expressão vaga), seguido de até 8 `{tipo: "tarefa_item", valor,
trecho, mensagem}`. Em `requisitos`, item do perfil marcado entre parênteses como em preparação ou em andamento não
conta como "tem" (sai "sustentado", evidência "em preparação: …"), e requisito com dois ou mais idiomas e um faltando
sai "lacuna" (evidência "falta: …").
Os links de download são `/arquivos/curriculos/{arquivos.pdf|docx}`.

**`DELETE /api/curriculo/{nome}`** **[local]** — a lixeira de um currículo, de uma carta ou de um conjunto de
respostas (specs 052 e 061). Apaga todos os arquivos do documento (`.json`, `.txt`, `.docx`, `.pdf` e `.meta.json`)
em duas fases (renomeia todos e só então apaga; se um estiver aberto em outro programa, desfaz e nada some) e tira o
nome da vaga (`curriculos` ou `documentos`) e, no currículo, da análise de reprovação (`curriculo_gerado`).
200 `{apagado: nome}`; 400 nome inválido; 404 não encontrado; 409 arquivo aberto em outro programa.

#### Análise de reprovação (checkbox no diálogo "Gerar currículo" de uma vaga; spec 049)

A IA tenta reprovar a pessoa para a vaga (recrutador criterioso), pergunta o que falta, e o currículo só sai depois das
respostas. A análise e a reescrita usam a mesma fila. Uma análise por vaga (a nova substitui), em
`dash/dados/reprovacao.json`.

- O catálogo com `vaga` ganha `reprovacao: {disponivel, motivo, anterior: ISO|null}`. `disponivel` é false quando a
  vaga não tem descrição.
- O estado ganha `tipo: "reprovacao"` e as situações `analisando` e `reescrevendo`.
- O meta do currículo gerado pela análise ganha `reprovacao: true`.

**`POST /api/curriculo/reprovacao`** **[local]**: "Analisar".
- Corpo: `{vaga_id, tecnicas}`, com as mesmas técnicas do `POST /api/curriculo`.
- 202: estado (`tipo: "reprovacao"`, `situacao: "analisando"`).
- 400: sem IA, sem perfil, vaga sem descrição, técnica inválida. 404: vaga não encontrada. 409: ocupado.

**`GET /api/curriculo/reprovacao?vaga={id}`**: devolve `{analise: Analise|null, pode_alterar}`. `Analise` tem:
- os dados gerais: `vaga`, `criada_em`, `tecnicas`, `curriculo_analisado: {tipo: vaga|base_arquivo|base_gerado|perfil,
  nome, rotulo}` e `avisos`;
- `motivos: [{i, grupo, motivo, trecho_cv|null, trecho_ok, trecho_vaga, perguntas: [n], sensivel, estado}]`, com
  `estado` em `nao_tenho|tenho|sem_resposta|sem_pergunta`;
- `perguntas: [{n, texto}]` e `respostas: {n: {resposta: nao|tenho|pular, relato?, destino?: perfil|so_aqui, levado?,
  revisado_em?}}`;
- o resultado: `reescritos: [{original, novo, motivos, avisos}]`, `curriculo_gerado`, `gerado_em`, `levados`,
  `para_revisar: [id]` (os relatos "Levar ao meu perfil" que esperam a revisão do perfil) e `levadas_em` (spec 050);
- os campos calculados: `resumo: {nao_tenho, tenho, sem_resposta}`, `pronta_para_gerar`, `respostas_mudaram` e
  `grupos: {chave: rótulo}`.

A ❌ vem só da resposta da pessoa. A frase da IA que afirma falta vira pergunta.

**`PUT /api/curriculo/reprovacao/{vaga_id}/respostas`** **[local]**: grava as respostas, também parciais.
- Corpo: `{respostas: {n: {resposta, relato?, destino?}}}`. O `destino` padrão é `so_aqui`.
- 200: `{analise}`.
- 400: pergunta inexistente, resposta inválida, destino inválido, ou mudança numa resposta já guardada em Seus relatos.
- 404: sem análise.

**`POST /api/curriculo/reprovacao/{vaga_id}/gerar`** **[local]**: "Reescrever e gerar o currículo".
- Corpo: `{}`.
- Faz três coisas:
  1. guarda em Seus relatos os ⚠️ com destino `perfil` (spec 050: o `perfil.md` só muda na revisão do perfil; enquanto
     isso, o relato já vale como fato nos pedidos à IA);
  2. reescreve os trechos genéricos só com o que foi confirmado;
  3. gera o currículo, com os ⚠️ `so_aqui` valendo como fatos só nesse pedido e os ❌ nunca como competência.
- 202: estado (`tipo: "curriculo"`, `situacao: "reescrevendo"`).
- 400: perguntas sem resposta, sem IA. 404: sem análise. 409: ocupado.
- `POST /api/curriculo/tentar` repete a análise, a reescrita ou a revisão do perfil que falhou.

#### Revisão do perfil ao levar relatos (spec 050)

"Levar ao perfil" passa por uma revisão: a IA propõe onde cada relato entra no `perfil.md` (o cargo certo,
Habilidades, Formação…), escrito como item de currículo e só com o que a pessoa contou; aponta as discordâncias com o
perfil em vez de escolher; a pessoa aceita item a item e grava. A origem é `vaga:<id>` (as respostas "Levar ao meu
perfil" da análise de reprovação que esperam revisão, `para_revisar`) ou `relatos` (ids marcados em Meu perfil → Seus
relatos). Uma revisão por origem (a nova substitui), em `dash/dados/revisao_perfil.json`. O estado de geração ganha
`tipo: "revisao_perfil"`, a situação `revisando` e, na origem `relatos`, o alvo `{perfil: true}`.

**`POST /api/perfil/revisao`** **[local]**: "Incorporar ao perfil" (origem `relatos`, spec 060) ou "Revisar e levar ao
perfil" (origem da vaga, spec 049).
- Corpo: `{origem, relatos?: [id]}` (`relatos` só na origem `relatos`, 1 a 20 ids).
- 202: estado. Na origem `relatos`, a geração **incorpora**: aplica direto no perfil.md os itens sem divergência
  (versão anterior guardada), marca `no_perfil` nos relatos sem divergência aberta e deixa na proposta só as
  discordâncias, para a aba Conflitos. Sem IA: 400 "Ligue uma IA para incorporar os relatos…" (o relato espera).
- 400: origem inválida, nenhum relato, sem perfil. 404: vaga sem análise, relato inexistente. 409: ocupado.

**`GET /api/perfil/revisao?origem=`** **[local]**: `{revisao: Revisao|null, pode_alterar, incorporacao}`. Na origem
`relatos`, `incorporacao` é a última incorporação que ainda dá para desfazer: `{anterior, relatos: [id], entrou:
[{tipo, secao, cargo, novo}], em}` ou `null` (nas outras origens, sempre `null`). `Revisao` tem `origem`,
`vaga|null`, `relatos: [id]`, `criada_em`, `itens: [{id, tipo: entra|muda|sai, secao, cargo|null, atual|null,
novo|null, relatos, avisos, valido, aceito, origem: ia|ferramenta|discordancia}]`, `discordancias: [{id, assunto,
trecho_relato, trecho_perfil|null, relatos, avisos, valido, opcao_relato: item|null, escolha:
perfil|relato|correcao|null, correcao}]`, `sem_fato: [id]`, `avisos`, `ia`, `gravada_em`, `anterior`, `aceitos` e os
calculados `situacao: pronta|gravada`, `pode_gravar`, `motivo` e `relatos_info: [{id, pergunta, relato, no_perfil}]`.
A conferência sem IA (revisao_perfil.py): linha ou lugar que não existe no perfil → `valido: false` (não pode ser
aceito); número, data ou nome fora dos relatos e do perfil, assunto sensível ou seção fora da revisão → aviso e
`aceito: false`; afirmação de falta da pessoa → descartado. O item "sai" da linha crua da seção "Relatos" vem da
ferramenta (`origem: "ferramenta"`).

**`PUT /api/perfil/revisao/decisoes`** **[local]**: `{origem, itens?: {id: bool}, discordancias?: {id: {escolha,
correcao?}}}`, também parciais. 200 `{revisao}`; 400 item inválido aceito, escolha desconhecida, correção vazia,
revisão já gravada; 404 sem revisão.

**`POST /api/perfil/revisao/gravar`** **[local]**: `{origem}`. Aplica sem IA só os itens aceitos e as escolhas das
discordâncias, grava o `perfil.md` (versão anterior em `anexos/perfis-anteriores/`), marca `no_perfil` nos relatos com
item aceito e, na origem da vaga, `revisado_em` nas respostas. 200 `{revisao, anterior, aceitos, relatos}`; 400
discordância sem escolha, nenhum item aceito; 404 sem revisão; 409 o perfil mudou desde a proposta (nada é gravado).

**`DELETE /api/perfil/revisao?origem=`** **[local]**: descarta a proposta (o perfil e os relatos não mudam). 200
`{revisao: null}`.

**`POST /api/perfil/revisao/desfazer`** **[local]** (spec 060): `{}`. Volta o perfil.md ao texto de antes da última
incorporação, devolve os relatos à caixa de entrada e descarta a proposta `relatos`. 200 `{ok: true}`; 404 sem
incorporação; 409 o perfil mudou depois dela (nada muda).

### 3.9 Kit da candidatura (detalhe da vaga → "O que esta candidatura pede")

O checklist vem no próprio objeto vaga (`checklist`) e é marcado com `PATCH /api/vagas/{id}` `{kit}`.

**`GET /api/kit/lista?vaga={id}`** — `{documentos: [meta]}` (cartas e respostas da vaga).
- Carta/mensagem: `{nome, tipo: "carta", formato: "carta"|"mensagem", limite, alvo, respostas: {por_que, problema,
  primeiro_movimento, tom, formato, limite?, idioma?}, idioma, palavras, caracteres, conferencia: {veredito, pontos:
  [{nivel, mensagem, valor}], palavras, ...}, pronto, arquivos: {txt, docx|null}, disponivel, texto, ia, criado_em}`
  (candidatura_ia.py:246-250).
- Respostas: `{nome, tipo: "respostas", alvo, itens: [{pergunta, sensivel: categoria|null, resposta, da_pessoa: bool,
  conferir?: string[]}], arquivos: {txt}, disponivel, ia|null, criado_em, atualizado_em}` (candidatura_ia.py:305-324).

**`POST /api/kit/carta`** **[local]** — "Escrever". Corpo `{vaga_id*, respostas: {formato: "carta"|"mensagem",
tom?: direto|caloroso|formal (padrão direto), por_que?, problema?, primeiro_movimento?, limite? (20-3000, padrão 400,
só mensagem), idioma? (pt, en, es, fr, de, it), guardar_relatos? (padrão true)}}`. As perguntas são opcionais (spec
035): a que ficar em branco a IA responde pelo perfil, pelos relatos e pela vaga; o que a pessoa escrever vale como
relato e, com `guardar_relatos`, fica em `dash/dados/relatos.json` (a carta pronta traz `relatos`: quantos guardou).
A carta vende a pessoa no primeiro parágrafo, com foco no problema da empresa que ela ajuda a resolver, em formato que
o ATS lê. O pedido leva as palavras-chave da vaga que o perfil sustenta (`conferir.avaliar_requisitos`); a conferência
da carta traz `palavras_chave: {citadas, total, faltando}` e aponta quando a carta usa menos da metade delas. 202 =
estado de geração (§3.8). Spec 053: o pedido proíbe citar diferencial que o perfil não tem e confessar falta; a
conferência da carta ganha um ponto `{tipo: "confissao", valor: <frase>, nivel: "conferir"}` para cada frase com "não
tenho", "não possuo", "I don't have" e parecidas, e a das respostas da IA (não as da pessoa) acrescenta a mensagem
"confessa uma falta…" em `conferir`.

A carta segue o padrão da spec 035 (US7): o corpo vem da IA (saudação, introdução com a vaga, "a vaga pede…",
"a vaga também destaca…", base técnica e fechamento), e o cabeçalho e a despedida vêm dos dados de contato salvos
(`candidatura/contato.py`), sem passar pela IA. O meta guarda `cabecalho`, `despedida` e, sem dados de contato,
`aviso_cabecalho`; a conferência e a contagem de palavras olham só o corpo.

**`POST /api/kit/carta/{nome}/pdf`** **[local]** — o PDF de uma carta que ficou sem ele (carta antiga ou conversão que
falhou), a partir do .docx, pelo LibreOffice ou pelo Word (spec 035). `{documento}` com `arquivos.pdf` e `disponivel.pdf`;
400 com o motivo (mensagem curta, sem LibreOffice nem Word). A carta nova já sai com `arquivos.pdf` (ou `aviso_pdf`).

**`POST /api/kit/verificar`** **[local]** — "Verificar" a carta editada pela pessoa (spec 035). Corpo `{vaga_id*, nome*
(a carta de base), texto* (o texto editado), guardar_relatos? (padrão true)}`. A IA incorpora as mudanças, corrige
gramática e ortografia e mantém estrutura, palavras-chave e tamanho; a conferência conta o que a pessoa escreveu como
fato dela. Grava uma versão nova (`origem: "verificada"`, `base`, `mudancas: string[]`); a anterior fica. O que a pessoa
acrescentou vira relato. 202 = estado de geração (§3.8, `tipo: "verificar"`); 400 texto vazio ou carta de outra vaga.

**`POST /api/kit/respostas`** **[local]** — "Preparar respostas". Corpo `{vaga_id*, perguntas*: string}` (uma por
linha, até 30). Perguntas sensíveis (autorização de trabalho, visto ou patrocínio, cidadania, salário ou
pretensão, deficiência, relocação, diversidade; candidatura_ia.py:44) **não vão para a IA** e voltam com
`sensivel` = a categoria. 202 = estado de geração.

Erros das duas: 400 (falta resposta, sem IA, sem perfil, vaga não encontrada); 409 `{erro, estado}`.

**`PUT /api/kit/respostas/{nome}`** **[local]** — "Salvar as suas respostas". Corpo `{pessoa: {"<nº da pergunta, de 1>":
texto}}`. Grava como a pessoa escreveu. Resposta `{documento: meta}`. Erro 400.

### 3.10 Entrevista (botão Preparar entrevista, no cartão em Entrevista e no detalhe)

Todas **[local]**. `{vid}` é o id da vaga. Vaga inexistente: 400 "vaga não encontrada" (id inválido: 404).

**`GET /api/entrevista/{vid}`** — `{vaga: {id, titulo, empresa, etapa, entrevista_em}, dossie: {titulo, empresa, local,
plataforma, salario, moeda, url, url_candidatura, resumo, encaixe, lacunas, alertas, autorizacao, contratacao, ingles,
fuso, riscos, anotacao, aderencia (só os preenchidos; os de análise no formato do objeto vaga), texto_empresa,
resumo_ia: {itens: [{ponto, origem: vaga|texto|deducao, trecho}], data}|null}, perguntas: [{texto, texto_en, tipo:
comportamental|tecnica, porque, origem: padrao|requisito|lacuna|rodada|ia}], historias: [{id, titulo, situacao, tarefa,
acao, resultado, reflexao, conquista, perguntas, conferir, criada_em, atualizada_em}], salario: {faixa, moeda, pretensao,
pontos: string[]}, simulacao: {idioma?, respostas: [{pergunta, resposta, retorno|null, data}]}, rodadas: [{data, etapa,
perguntas, bem, mal, proximos}], existe_perfil, ia: bool}` (entrevista.py:160-224).

| Rota | Corpo | Resposta | Aba / botão |
|---|---|---|---|
| `PUT /api/entrevista/{vid}/empresa` | `{texto}` (até 20.000; colado pela pessoa) | `{texto_empresa}` | Dossiê → Salvar o texto |
| `POST /api/entrevista/{vid}/resumo` | `{}` | `{resumo: {itens, data}}` | Dossiê → Resumir com IA |
| `POST /api/entrevista/{vid}/perguntas` | `{}` | `{perguntas}` (lista completa atualizada) | Perguntas → Mais perguntas com IA |
| `POST /api/entrevista/{vid}/historias` | `{}` | `{rascunhos: [história sem id, com conferir]}` — **não grava** | Histórias → Sugerir histórias com IA |
| `POST /api/entrevista/historias` | `{historia: {id? (atualiza), titulo*, situacao, tarefa, acao, resultado, reflexao, conquista, perguntas, conferir}}` (título e situação ou ação) | `{historia}` | Salvar esta história |
| `DELETE /api/entrevista/historias/{id}` | — | `{ok: true}` | Remover (dois cliques) |
| `POST /api/entrevista/{vid}/simulacao` | `{pergunta*, resposta*, idioma: "pt"\|"en", retorno?: false}` | `{retorno: {funcionou, faltou, mais_forte, conferir}\|null, simulacao, treinar: string[]}` (sem IA, `retorno` null) | Simular → Enviar resposta |
| `POST /api/entrevista/{vid}/rodada` | `{data, etapa, perguntas: string (uma por linha) ou string[], bem, mal, proximos}` | `{rodada}` | Depois → Salvar anotação |

Erros: 400 com a mensagem (sem IA, IA fora do formato, campos vazios).

### 3.11 Contas conectadas e candidaturas (botão Atualizar candidaturas)

Todas **[local]**. Portais ativos: `gupy`, `indeed` e `nerdin` (spec 059; LinkedIn desativado: 404 "portal desconhecido"). A
leitura só lê a área logada numa janela do navegador da própria ferramenta, com o login feito pela pessoa;
nada é gravado até ela aplicar o que marcou.

**`GET /api/contas`** — `{navegador: bool (Edge ou Chrome achado), ultima: ISO|null, portais: [{nome, plataforma,
icone (SVG do código do servidor), conectado: bool, aviso_login}]}`.

**`GET /api/candidaturas/estado`** — `{situacao: "parada"|"lendo"|"aguardando_login"|"pronta", portal?, inicio?, fim?,
resultado: null|{itens: [item], historico: [item], sem_mudanca: number, erros: {Plataforma: mensagem}, lidas_em}}`.
Item: `{chave, portal, plataforma, tipo: "mudar"|"quadro"|"nova"|"historico", vaga_id|null, titulo, empresa,
de: {etapa, resultado}|null, para: {etapa, resultado}, status (texto do portal), nota, avisos: string[], data, url,
marcado: bool}` (sincronia.py:32-86).

| Rota | Corpo | Resposta | Botão |
|---|---|---|---|
| `POST /api/contas/{portal}/conectar` | — | `{ok: true}` (abre a janela no login do portal) | Conectar |
| `POST /api/contas/{portal}/pronto` | — | `{conectado: bool}` (false = login ainda não concluído) | Pronto |
| `POST /api/contas/{portal}/desconectar` | — | `{ok: true}` (apaga a sessão do portal na janela) | Desconectar |
| `POST /api/candidaturas/ler` | — | estado `{situacao: "lendo", portal, inicio}`; 409 "conecte pelo menos um portal" | Atualizar agora / Ler de novo |
| `POST /api/candidaturas/aplicar` | `{chaves: string[]}` (até 500) ou `{historico: true}` | `{aplicados: number, erros: string[]}`; 400 sem proposta | Aplicar N mudanças / Importar como histórico |

Erros de navegador ou portal: 409 com a mensagem. O Desconectar só apaga o perfil inteiro da janela se não sobrar
nenhuma conta nem portal com login conectado (3.11c).

**Colar e-mail** (spec 063, `dash/colar_email.py`): no mesmo diálogo, sem precisar de portal conectado. A pessoa cola
o corpo de cada e-mail numa caixa; a leitura só propõe, e a última leitura fica só na memória do servidor (o texto não
é gravado). Com IA ligada, o que as regras não reconhecem vai à IA num pedido só (corpo sem endereços e cabeçalhos +
lista de candidaturas id/empresa/cargo/etapa); a resposta só vale com tipo válido, vaga da lista e trecho copiado do
e-mail.

| Rota | Corpo | Resposta | Botão |
|---|---|---|---|
| `POST /api/candidaturas/email/ler` | `{emails: string[]}` (até 20, cada até 20.000 caracteres) | `{itens: [itemEmail], ia: {usada, nome, erro}, lidas_em}`; 400 "cole pelo menos um e-mail" | Ler |
| `POST /api/candidaturas/email/aplicar` | `{itens: [{chave, vaga_id?, tipo_email?}]}` (até 20) | `{aplicados, anotados, erros: string[]}` (`aplicados` conta tudo o que foi gravado; `anotados`, as que foram só anotação); 400 sem leitura | Aplicar N mudanças |
| `GET /api/candidaturas/email/vagas?q=` | — | `{vagas: [{id, titulo, empresa, etapa}]}` (até 30; sem `q`, as de Aplicações) | busca da candidatura |

itemEmail: os campos do item das contas, com `portal: "email"`, `plataforma: "E-mail"`, `tipo: "mudar"|"quadro"|"anotar"|
"escolher"|"nao_reconhecido"`, `para` nulo sem tipo, e mais `tipo_email` (`recebida`, `entrevista`, `proposta`,
`negativa`, `cancelada`, `desistencia`, `contratacao` ou null), `rotulo`, `trecho`, `opcoes: [{id, titulo, empresa,
etapa}]`, `alerta` (achado do filtro de integridade, spec 034) e `por_ia`. Ao aplicar, a mudança é recalculada com o
card como está: etapa à frente muda (e `etapa_em` = hoje); etapa igual, anterior ou card encerrado só anota. Sempre
acrescenta às Anotações `dd/mm/aaaa — e-mail de <rótulo>: "<trecho>"`. O trecho e o tipo vêm do servidor; a página só
manda a vaga e o tipo que a pessoa escolheu quando a proposta não tinha.

### 3.11c Portais com login (Filtros da busca → Portais com login; spec 041)

Todas **[local]**. Portais que só mostram a busca de vagas depois do login; o primeiro é `mygreenhouse` (MyGreenhouse
Jobs). Ligar e desligar é pela lista `fontes` dos filtros (`PUT /api/config`), com a confirmação do `aviso_risco` na
página. A leitura roda só na busca iniciada pelo botão Buscar da página; a busca do terminal ou do chat deixa o portal
de fora com um aviso.

**`GET /api/portais-login`** — `{navegador: bool, portais: [{nome, rotulo, termos, aviso_risco, aviso_login, ligado,
conectado, situacao: "desligado"|"em_espera"|"desconectado"|"conectado", espera: {ate, motivo}|null}]}`. A situação
segue essa ordem: desligado (fora de `fontes`), em espera depois de um bloqueio, sem conexão, conectado.

| Rota | Corpo | Resposta | Botão |
|---|---|---|---|
| `POST /api/portais-login/{portal}/conectar` | — | `{ok: true}` (abre a página de login numa aba da janela, na frente) | Conectar |
| `POST /api/portais-login/{portal}/pronto` | — | `{conectado: bool}` (confere o login só pelo endereço da aba; false = login não encontrado) | Pronto |
| `POST /api/portais-login/{portal}/desconectar` | — | `{ok: true}` (apaga a sessão do portal e a do login pelo LinkedIn; sem outra conexão, o perfil inteiro) | Desconectar |

Portal fora da lista: 404 "portal desconhecido". Erro de navegador: 409 com a mensagem.

### 3.11b Candidatura assistida (detalhe da vaga → Candidatura; card → Candidatar com ajuda; Meu perfil → Informações básicas → contato, respostas e sites; Atualizar candidaturas → logins)

A página lê `GET /api/candidatura` em dois lugares (spec 036):
- **Meu perfil → Informações básicas**: dados de contato, respostas guardadas (`memoria`) e sites (`dominios`);
- **Atualizar candidaturas**: o login guardado de cada portal (`credenciais`).

Spec 027. Todas **[local]**. A ferramenta **preenche campos** da página aberta na janela dela (a mesma das contas
conectadas). Ela **nunca clica** em botão ou link, nunca aperta Enter e nunca envia: quem avança e envia é a pessoa.
O recurso é ligado **vaga a vaga**, com o aviso de risco aceito a cada vez. A chave fica na vaga:
`candidatura_assistida: {ligada: bool, em: "AAAA-MM-DD"}`, que vem em `/api/vagas`. Numa vaga sem a chave ligada,
as rotas `vaga/{id}/abrir|ler|preencher|login` respondem 409.

**`GET /api/candidatura`** devolve:

```text
{aviso: texto do aviso de risco, navegador: bool, memoria: [{chave, pergunta, resposta, categoria, em}],
 dominios: {conhecidos: [{portal, rotulo, dominios, tem_login}], bloqueados: [{dominio, motivo}],
            liberados: [{dominio, em}]},
 credenciais: [{portal, rotulo, login: [host], guardada, usuario, final (4 últimos caracteres), no_ambiente}],
 contato: {nome?, sobrenome?, email?, telefone?, cidade?, estado?, pais?, linkedin?, portfolio?, endereco?, cep?},
 campos_contato: [nomes dos campos]}
```

A senha nunca volta.

**Dados de contato** (spec 033). Eles preenchem os campos de contato de qualquer formulário, sem IA: o campo é
reconhecido pelo `autocomplete`, pelo tipo e por sinônimos em português e inglês, e a pergunta inteira precisa bater.
Ficam em `dash/dados/contato.json`, fora do Git, e nunca vão para a IA.
- `POST /api/candidatura/contato/proposta` (sem corpo) → `{dados, fontes: {campo: "currículo"|"respostas
  anteriores"|"filtros da busca"}, avisos}`. Lê do currículo base, das respostas guardadas e dos filtros, sem gravar.
- `PUT /api/candidatura/contato` `{dados: {campo: valor}}` → `{contato}`. Erro 400 com a regra: "e-mail inválido", "o
  LinkedIn precisa ser um link do linkedin.com…", "parece um documento (CPF, RG ou data de nascimento) em <campo>…".
- `DELETE /api/candidatura/contato` → `{contato: {}}`.

Item de `itens`, devolvido por `ler`:

```text
{chave, tipo: "texto"|"area"|"selecao"|"lista"|"unica"|"multipla"|"caixa"|"arquivo"|"senha"|"data"|"outro",
 (lista = lista com busca, ex.: react-select do Greenhouse; as opções são lidas abrindo a lista)
 tipo_html, rotulo, obrigatorio, limite (0 = sem limite),
 opcoes: [{valor (índice em texto), texto, vazia}], valor (atual),
 marca: "comum"|"sensivel"|"cadastro"|"consentimento"|"arquivo"|"senha"|"outro",
 motivo (por que fica com a pessoa), proposta, conferir: string[]}
```

Formato da `proposta`, por tipo:
- **texto:** o texto;
- **selecao, lista e unica:** o índice da opção;
- **multipla:** os índices separados por vírgula;
- **caixa:** `"sim"` ou `"nao"`;
- **vazia:** sem proposta (a pessoa escreve).

| Rota | Corpo | Resposta |
|---|---|---|
| `PUT /api/candidatura/vaga/{id}` | `{ligada: bool, aceitar_aviso?: bool}` | `{vaga}` (com o kit); 409 ao ligar sem `aceitar_aviso`; 404 vaga inexistente |
| `POST /api/candidatura/dominios` | `{dominio: "host", acao: "liberar"\|"revogar"}` | `{dominios}`; 409 para domínio bloqueado ou inválido |
| `PUT /api/candidatura/credenciais/{portal}` | `{usuario, senha}` | `{credenciais}` (grava no `.env`); 409 para portal sem login central |
| `DELETE /api/candidatura/credenciais/{portal}` | — | `{credenciais}` |
| `POST /api/candidatura/vaga/{id}/login` | — | `{portal, rotulo, preenchidos: ["usuario","senha"], aviso}`; 409 fora do host exato de login, sem credencial ou com mais de um campo de senha |
| `POST /api/candidatura/vaga/{id}/abrir` | — | `{ok, url, dominio}`; abre o link da vaga na janela e a traz para a frente |
| `POST /api/candidatura/vaga/{id}/ler` | — | `{pagina: {url, dominio: {host, permitido, portal, origem, bloqueado, pode_liberar}, etapa: "perguntas"\|"login"\|"teste"\|"bloqueio"\|"desconhecida", aviso, assinatura}, itens, aviso_ia, ia}`. Os `itens` (com a proposta da IA) só vêm com `etapa: "perguntas"` e domínio permitido. Nada vai à IA antes disso |
| `POST /api/candidatura/vaga/{id}/auto` | — | "Preencher esta página": `{pagina, preenchidos: [{chave, rotulo, texto, fonte: "seus dados de contato"\|"sua resposta anterior"\|"seu perfil", conferir}], perguntas: [item + {lembrar, relato}], na_janela: [{chave, rotulo, motivo}], aviso_ia, aviso, documento}`. Preenche primeiro os campos de contato com os dados de contato salvos (spec 033, sem IA), depois com a memória (inclusive sensível) e com a IA (só campos comuns); `perguntas` é o que precisa da pessoa |
| `POST /api/candidatura/vaga/{id}/preencher` | `{assinatura, respostas: [{chave, valor, trocar?}], lembrar?: bool (padrão true), guardar_relatos?: bool (padrão true)}` | as respostas da pessoa (podem ir em pergunta sensível e dado cadastral, nunca em aceite, arquivo ou senha): `{preenchidos: [{chave, rotulo, valor, texto, fonte: "seu relato (adaptado pela IA)"\|"seu relato"\|"sua resposta"}], ficaram, aviso, aviso_ia, ia, lembradas, relatos, documento}`. Na pergunta comum de texto (item com `relato: true` em `auto`), o valor é um relato: a IA o transforma na resposta (um pedido por clique; sem IA, vai o relato cortado no limite) e, com `guardar_relatos`, ele fica em `dash/dados/relatos.json` (spec 035); 409 se a página mudou, se o domínio não está liberado ou se há bloqueio |
| `DELETE /api/candidatura/memoria/{chave}` | — | `{memoria}`; 404 se não existe |

Regras do servidor:
1. Só preenche campos `comum`, sem pisar em valor que já existe (salvo `trocar`).
2. Perguntas sensíveis e credenciais nunca vão à IA.
3. As respostas preenchidas viram um documento `respostas` no kit da vaga (`origem: "candidatura_assistida"`).
4. Domínios bloqueados (LinkedIn, Indeed, JobGether) não podem ser liberados.

### 3.12 Arquivos

| Rota | Resposta |
|---|---|
| `GET /arquivos/curriculos/{nome}` | arquivo de `curriculos/`: `nome` = `[a-z0-9-]{1,90}.(pdf\|docx\|txt)`; PDF abre no navegador, DOCX e TXT baixam; 404 se não existe |
| `GET /arquivos/curriculo-base/{pt\|en}` **[local]** | o currículo marcado da pessoa naquele idioma (PDF ou DOCX); 404 sem marcação |
| `GET /`, `/index.html` e `/{arquivo}` | a página, servida de `dash/front/` (só `.html .js .css .svg .png .woff2`, só os arquivos da pasta); sem build, `/` mostra uma página avisando. O build usa caminhos relativos (`./assets/...`), que valem também no Live Server |
| `GET /novo`, `/novo/` e `/novo/{arquivo}` | 308 para o mesmo endereço na raiz (o front novo ficava ali enquanto o dashboard antigo existia) |
| `GET /favicon.ico` | 204 vazio |

Na página, são links `<a target="_blank">` com o endereço da API na frente (`urlArquivo("/arquivos/...")`).

### 3.13 Versão

**`GET /api/versao`** — consultado a cada 4 s. `{versao: number (sobe a cada escrita no banco; mudou =
recarregar /api/vagas), analisando: bool (IA dando notas), ia_erro: {motivo, em}|null (última análise automática
falhou), ia_alerta: {nome, modelo, motivo, em, em_uso}|null (a IA principal falhou na última tentativa; spec 032; `em_uso`, a reserva que respondeu depois, ver §3.5), busca: {situacao, origem} (inclui `externa` para busca do terminal/chat), verificando: string[] (vagas do
Forçar verificar: a atual e a fila), verificando_agora: string|null (a vaga em verificação agora; spec 056), aguardando: {id: {motivo: "busca"|"espera", portal?, ate?}} (spec 057), falhas: {id: {motivo, em}} (Forçar verificar que não deu nota)}`. Também serve para saber
se o servidor está no ar.

## 4. Comportamentos que a página mantém

Conferidos na página; a maior parte também é garantida pelo servidor.

1. **Confirmar antes de gravar ou apagar.**
   - Remover de Aplicações e "Marcar todas como não seguidas" pedem um segundo clique ("Confirmar remoção",
     "Confirmar: marcar todas"); remover história também. "Recomeçar" o perfil pede `confirm()`.
   - Perfil: com perfil existente, "Ver o que muda" mostra as diferenças antes de "Confirmar e gravar".
     Filtros propostos (primeiros passos, cargos-alvo, currículo) são só proposta até o botão de gravar.
   - IA no Adicionar Vaga só **preenche o formulário**; a pessoa confere e clica em adicionar.
   - Contas conectadas: a leitura só propõe; grava só os itens marcados, ou o histórico com botão próprio.
   - Rascunhos de histórias da IA não são salvos até "Salvar esta história".
2. **IA só no clique, com aviso de custo.** Busca, currículo, carta, respostas, análises e entrevista abrem
   um diálogo (ou botão explícito) que diz qual IA vai rodar e, se a cobrança é por uso, que consome créditos.
   O painel IA lista o que é enviado ao provedor antes de salvar. A nota automática das vagas novas roda
   sozinha só quando a pessoa já escolheu uma IA. Sem IA, os botões levam ao painel IA em vez de chamar.
3. **Nada é enviado em nome da pessoa.**
   - "Candidatar no …" só abre a página do portal, e "Enviar por e-mail" só abre o programa de e-mail (`mailto:`).
   - Cartas e respostas são para copiar e colar.
   - Os lembretes de follow-up só lembram ("a mensagem é você quem escreve e envia").
   - A candidatura assistida (3.11b) só preenche campos. Ela sempre termina com "Confira na janela e clique você
     em Continuar ou Enviar".
   - Não há rota de envio de candidatura.
4. **Perguntas sensíveis são da pessoa.** Autorização de trabalho, visto, cidadania, salário, deficiência,
   relocação e diversidade não vão para a IA (servidor) e o front deixa o campo para ela escrever.
5. **Contas conectadas só leitura.**
   - A leitura não muda nada no portal, e o login é feito pela pessoa na janela da ferramenta.
   - A única senha que a página recebe é a da credencial da candidatura assistida, que a pessoa guarda no campo de
     senha. Ela vai para o `.env` e nunca volta: a página só recebe os 4 últimos caracteres. Chaves de API: campo de senha, e só os 4 últimos caracteres voltam.
6. **Texto da internet é texto.** Descrição, título, empresa, posts, mensagens dos portais e respostas da IA
   passam por escape de HTML; a descrição usa um markdown mínimo aplicado **depois** do escape
   (`src/components/TextoDaVaga.tsx`, que monta elementos, sem HTML); links só `http`/`https`, abertos com
   `target="_blank" rel="noopener"`.
7. **Respeito aos portais.** O botão Buscar vagas fica desligado durante uma busca, até `proxima_em` e com
   portal em espera; o front repete o pedido com `confirmar_recente`/`confirmar_espera` só depois de mostrar
   o aviso na confirmação.
8. **Só leitura de outro aparelho.** Com `pode_alterar: false` (ou 403), desligar botões que gravam.
</content>
</invoke>
