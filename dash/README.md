# dash: o dashboard da ferramenta

App local (Python, só biblioteca padrão) que mostra as vagas e o funil de candidaturas.

```
python dash/servidor.py            # abre http://127.0.0.1:8765
python dash/servidor.py --rede     # também acessível de outros aparelhos da sua rede (ex.: celular no Wi-Fi)
```

No Windows dá para dar dois cliques em `abrir-dashboard.bat`; no macOS/Linux, `./dash/abrir-dashboard.sh`.
No VS Code, a tarefa **Dashboard** sobe o servidor ao abrir a pasta, e a página também abre pela
extensão Live Server (`dash/front/index.html`): aberta assim, ela fala com o servidor em
`127.0.0.1:8765`, que aceita páginas abertas neste computador (`127.0.0.1`/`localhost` em outra
porta) e continua recusando outros sites. O servidor precisa estar no ar: sozinho, o Live Server
só entrega o arquivo.

- **Aplicações:** kanban Salva → Aplicação Enviada → Entrevista → Proposta Recebida →
  Encerrada (arraste os cartões, use Avançar ou a etapa no detalhe), com anotações, resultado (não
  aprovado, desisti, vaga cancelada, sem resposta, contratado), filtro por plataforma e visão em
  lista.
- **Limpeza** (spec 054, Filtros da busca → Limpeza ou `PY dash/banco.py limpar`): critérios por grupo, prévia e
  arquivamento das vagas antigas (ficha curta, sem descrição; a busca não as traz de volta). As aplicações sem
  retorno passam para Encerrada, Sem resposta. Cópia do banco antes de gravar.
- **Métricas & Funil:** os números e o funil e, depois deles, **O que as vagas pedem** (spec 045,
  `src/components/RequisitosVagas.tsx`). O resumo vem pronto de `GET /api/requisitos` (`dash/requisitos.py`),
  para a seleção escolhida: Em Aplicações ou Todas as vagas analisadas, e a área. Ele traz as habilidades,
  as certificações e cursos, o tempo de experiência, a formação, os idiomas, a senioridade, o modelo, a
  contratação e Suas habilidades (o perfil comparado pelo nome, sem IA). O botão **Ler os requisitos** lê
  em segundo plano, com a IA escolhida, as vagas da seleção sem o campo `requisitos`, grava só esse campo e
  mostra o andamento com Parar. A seleção fica no navegador (`mpt_pref_metricas_requisitos`).
  Os 16 blocos do painel são widgets (spec 046, `src/components/painel/`): grade de 12 colunas e linhas de 4 px
  com a biblioteca `react-grid-layout` (MIT, só no build da página, feito pela Action). **Organizar painel** liga
  arrastar pelo título e redimensionar pelo canto; a altura acompanha o conteúdo até a pessoa mudá-la
  (**Altura do conteúdo** desfaz), e o conteúdo se ajusta à largura do widget por consultas de contêiner.
  **Restaurar o padrão** apaga o layout, que fica no navegador (`mpt_pref_metricas_layout`, lido com tolerância a
  widget novo, widget que saiu e texto ilegível). Abaixo de 768 px de largura, uma coluna na ordem do layout, sem
  edição.
- **Adicionar Vaga:** cole o link. O servidor lê a vaga (Indeed e LinkedIn pelas APIs
  públicas; Gupy pelo MCP público de candidatos dela; startup.jobs pelo MCP público do
  site; Nerdin, InfoJobs, Vagas.com e EY pela página pública da vaga, sem pedido durante a espera
  do InfoJobs e do Vagas.com depois de um bloqueio; FullStack pelo detalhe público da vaga, com o id da busca e sem
  pedido durante a espera; outros sites pelos dados
  estruturados JobPosting da página; o JobGether não é lido, porque a página recusa a ferramenta: o formulário abre
  para completar, com o id da busca), grava em Vagas Nacionais ou Vagas Internacionais e, se houver uma IA ligada
  (botão **IA**), pede a análise em segundo plano (`analise.py`). Se a vaga já está
  no dashboard, mesmo vinda de outro portal (link igual ao de candidatura de um cartão,
  ou mesmo cargo e empresa encontrados nos últimos 60 dias), avisa onde ela está e não
  duplica. Se não der para ler, o formulário abre com o que deu, para completar; dali
  dá para mandar para Vagas Nacionais (ou Vagas Internacionais) ou direto para Aplicações.
- **Forçar verificar:** toda vaga sem nota de Vagas Nacionais e Vagas Internacionais (Para decidir e Fora dos critérios) tem, embaixo de
  Seguir / Não seguir, o botão **Forçar verificar**. Ele manda só aquela vaga para a IA, na frente da análise
  automática (`POST /api/vagas/<id>/analisar`, só deste computador); o cartão mostra "Verificando…" e a nota chega
  em alguns minutos, ou o motivo, se não deu. Se a vaga está com descrição pendente, a ferramenta lê a descrição
  dela antes (um pedido ao portal, fora da espera depois de um bloqueio e fora de uma busca); sem o texto, a nota
  sai marcada **nota sem a descrição** (provisória) e é refeita quando a descrição chegar. Sem IA ligada, o botão
  só avisa.
- **Vagas Nacionais:** o que as buscas trouxeram, em três abas: Para decidir,
  Não seguidas e **Fora dos critérios** (as seguidas ficam em Aplicações; Fora dos critérios são as vagas que furaram os filtros da
  busca, com o motivo). "Seguir com a vaga" manda para a coluna Salva, inclusive a
  partir de Fora dos critérios; "Não seguir" marca como visitada e a vaga não volta nas
  próximas buscas. Vagas com nota abaixo de 50 ficam recolhidas. Ordem por aderência
  (padrão), plataforma, modo de trabalho ou data de publicação; no empate, maior nota
  primeiro. Filtros por senioridade, modo de trabalho, aderência mínima e dias desde a
  publicação; a página lembra a ordem e os filtros escolhidos. Cada vaga mostra o termo
  de busca que a encontrou.
- **Vagas Internacionais** (spec 044): as vagas de fora, no mesmo componente de Vagas Nacionais (`TriageReport` com
  `area="internacional"`).
  - Ganha os filtros de moeda (dólar ou euro) e de visto ou relocation, que valem também para as vagas sem nota.
  - No cartão, mostra o país, a contratação e os sinais.
  - Tem os botões Filtros da busca internacional e Prontidão internacional, e uma linha compacta com os números da
    lista.
  - A ordem e os filtros ficam guardados à parte, na chave `mpt_pref_internacional_filtros` do navegador.
- **Filtros da busca** (botão em Vagas Nacionais): um formulário em quatro abas (spec 043), gravado de uma vez no
  `config.json` e válido a partir da próxima busca.
  - **Geral**: cargos, localidade, modo de trabalho (remoto no país e no exterior, híbrido e presencial na cidade),
    data de publicação, tipo de emprego, senioridade, moedas aceitas para vagas de fora e idiomas aceitos.
  - **Portais**: os portais da busca, os Portais com login e Próximos a mapear. Este é a lista fixa da ferramenta,
    só para leitura (`filtros.PORTAIS_A_MAPEAR`), com os portais em estudo e os que não deram, com o motivo.
  - **Portais internacionais**: as fontes do exterior, com o aviso quando a busca internacional está desligada.
  - **Empresas acompanhadas/excluídas**: as empresas que você acompanha e as empresas a excluir.

  O rodapé (conta de consultas, erro, Salvar filtros) fica à vista em todas as abas, e o painel abre sempre na
  Geral.
  - **Empresas que você acompanha** (specs 031 e 042): o link da página de vagas de qualquer empresa, reconhecido pelo
    botão Adicionar (Greenhouse, Lever, Ashby, Teamtailor, o site da EY ou página própria, lida pela IA).
  - **Portais com login** (spec 041): os portais que só mostram a busca depois do login (o MyGreenhouse Jobs), numa
    seção própria da aba Portais, desligados por padrão. Ligar pede a confirmação do aviso de risco; Conectar abre a página de login
    na janela da ferramenta, Pronto confere o login e Desconectar apaga a sessão. Rodam só no botão Buscar da página;
    se o login caiu, a janela vem para a frente e a busca mostra "Aguardando login" por até 3 minutos.

**A página:** é feita em React (branch `frontend-react`) e montada na nuvem pelo GitHub Actions, que grava o
resultado pronto em `dash/front/`; quem usa continua só com o Python. O processo está em `specs/022-front-react/`
e `specs/025-front-unico/`. O endereço antigo `/novo/` leva para a página em `/`.

**Tema:** claro, escuro ou o do sistema, pelo botão no topo (a escolha fica só neste navegador).

A página confere o banco a cada poucos segundos, então uma busca gravada aparece
sozinha.

## Arquivos

| Arquivo | Para quê |
|---|---|
| `servidor.py` | Servidor local: serve a página e a API (`/api/vagas`, `/api/vagas/link` para adicionar pelo link, `/api/versao` com o aviso de análise em andamento e as vagas em verificação (`verificando`, `falhas`), `/api/vagas/<id>/analisar` para o Forçar verificar, `/api/buscas/ultima`, `/api/config` para ler e gravar os filtros da busca, `/api/ia` para a IA escolhida e `/api/perfil/…` para os primeiros passos: estado, envio e remoção de materiais, rascunho, progresso, prévia, gravação do perfil e filtros propostos; `/api/busca…` para buscar vagas pela página: plano, andamento, iniciar, cancelar e pedir a nota de novo; `/api/curriculo…` para gerar o currículo pela página: catálogo das técnicas, estado, lista, gerar e tentar de novo; `/api/entrevista/…` para preparar a entrevista: preparação da vaga, texto da empresa, resumo, perguntas e histórias com IA, salvar e remover histórias, simulação e anotações; e `/arquivos/curriculos/<nome>.pdf|.docx`, que serve só os arquivos dessa pasta). Só aceita pedidos da própria página; enviar arquivos, gerar o rascunho e gravar, só do próprio computador. |
| `banco.py` | Acesso ao SQLite e comandos `quadro`, `pendentes`, `analisar`, `vaga` (dados completos de uma vaga) e `anotar` (acrescenta uma linha às anotações). |
| `buscador.py` | Busca de vagas pela página: roda a mesma busca do `vagas.py` em segundo plano, com andamento, cancelamento entre consultas, uma busca por vez no computador (trava em `.cache/busca.trava`, compartilhada com o terminal) e intervalo mínimo de 30 minutos entre buscas. Com IA e perfil, as vagas novas ficam para a análise automática. |
| `gerador.py` | Currículo pela página: no clique, pede o currículo à IA escolhida (`curriculo_ia.py`, na raiz), gera os arquivos e a conferência, uma geração por vez, com andamento e "tentar de novo". |
| `analise.py` | Análise automática: manda à IA escolhida (`ia.py`, na raiz) o perfil, as regras de nota da skill e as vagas que esperam nota, em lotes de 10, e grava a resposta com o provedor e o modelo usados. Uma análise por vez; a última falha aparece na página. |
| `front/` | A página, em `http://127.0.0.1:8765`: o build da branch `frontend-react` (React), gerado pelo GitHub Actions (`.github/workflows/front.yml`) com a origem em `ORIGEM.json`. Não se edita à mão: o código-fonte fica na `frontend-react`. |
| `API.md` | O contrato das rotas do servidor, que a página usa. |
| `abrir-dashboard.bat` / `.sh` | Atalhos para iniciar o servidor. |
| `dados/` | `candidaturas.db` e `backup/` (uma cópia por dia, guarda as 10 últimas). Fora do Git. |

## Dados

### Tabela `vagas` (um registro por vaga)

O ID é o do portal nas vagas da busca e nas do Indeed adicionadas pelo link (o `jk` de 16
caracteres), `gupy-…` nas da Gupy (busca e link),
`startupjobs-…` nas do startup.jobs (busca e link), `li-…` nas do LinkedIn, `nerdin-…` nas da Nerdin (busca e link),
`infojobs-…` nas do InfoJobs e `vagascom-…` nas do Vagas.com, `jobbol-…` nas do Jobbol (busca e link), `ey-…` nas da EY e `fullstack-…` nas
da FullStack (busca e link), `greenhouse-<empresa>-<id>` nas do MyGreenhouse (o mesmo id das empresas acompanhadas),
`teamtailor-<site>-<número>` nas das empresas no Teamtailor, `pagina-<empresa>-<cargo>` nas da página própria de uma
empresa (lida pela IA), `jobgether-…` nas do JobGether (busca e formulário com o link), `web-…` nas de
outros sites e `m-…` nas preenchidas à mão.

| Campo | Valores |
|---|---|
| `origem` | `busca` (veio de `vagas.py`), `link` (Adicionar Vaga pelo link; fica em Vagas Nacionais ou Vagas Internacionais como as da busca) ou `manual` (formulário, direto em Aplicações) |
| `plataforma` | `Indeed`, `LinkedIn`, `Gupy`, `InHire`, `Catho`, `Startup Jobs`, `Nerdin`, `InfoJobs`, `Vagas.com`, `Jobbol`, `EY`, `JobGether`, `FullStack`, `MyGreenhouse`, `Teamtailor`, `Site da empresa`, `Outra` (e as fontes do exterior) |
| `outras_plataformas` | outros portais onde a mesma vaga apareceu (na mesma busca, numa busca seguinte ou pelo Adicionar Vaga). O dashboard mostra uma etiqueta por plataforma, inclusive a do link de candidatura (vaga do Indeed com candidatura na Gupy também leva a etiqueta Gupy), e o filtro de plataforma acha a vaga por qualquer uma |
| `titulo`, `empresa`, `local`, `url`, `descricao` | dados da vaga |
| `publicada_em`, `encontrada_em` | `AAAA-MM-DD` |
| `salario`, `tipo`, `remoto`, `url_candidatura` | quando o portal informa |
| `termos`, `grupos`, `ids_relacionados`, `busca_id`, `jk` | controle da busca: termos que acharam a vaga, de qual grupo de consultas veio (`remoto`, `local` = cidade, `internacional:<país>`), anúncios repetidos e ids da mesma vaga em outros portais, de qual busca veio |
| `area`, `pais_vaga` | `nacional` ou `internacional` e o país (ou região) da vaga: pela consulta que achou a vaga ou pelo local; nas vagas antigas, deduzidos pelos grupos da busca |
| `idioma` | idioma da vaga (`pt`, `en`, `es`…), detectado sem IA ou lido pela análise; base do filtro `idiomas_aceitos` |
| `restricao_local` | onde a vaga aceita candidatos, como o portal informa (ex.: `USA, Canada`, `Worldwide`); base da elegibilidade |
| `ats` | sistema de candidatura (`greenhouse`, `lever`, `ashby`, `teamtailor`), quando conhecido; o detalhe mostra o botão "Candidatar no …" e, quando o link da vaga ou o de candidatura é de um desses sistemas, "Acompanhar empresa" (`POST /api/empresas`) |
| `autorizacao`, `contratacao[]`, `ingles`, `fuso`, `sistema_candidatura`, `pede[]`, `riscos[]` | o que a análise leu sobre a candidatura, cada um com a `frase` do anúncio (opções em `dash/kit.py`) |
| `kit` | o que a pessoa marcou no checklist: `estados` por item (`a_fazer`, `pronto`, `nao_se_aplica`), `extras` e `removidos` |
| `lembretes`, `entrevista_em` | lembretes de follow-up marcados (`feito`, `dispensado`, `parar`, valem para a etapa e a data em `base`) e a data da entrevista |
| `documentos[]` | cartas e respostas de formulário geradas pela página (`tipo`, `nome` dos arquivos em `curriculos/`) |
| `checklist`, `lembretes_pendentes` | calculados pelo servidor a cada leitura (não gravados) |
| `sinais` | sinais positivos lidos no anúncio sem IA ("Oferece patrocínio de visto", "Oferece relocation" e as suas frases positivas); etiqueta verde na listagem, no card e no detalhe |
| `triagem` | `pendente` (em Vagas Nacionais ou Vagas Internacionais), `seguir` (foi para Aplicações), `visitada` (não seguir), `fora` (furou os filtros da busca) |
| `motivo_fora[]` | por que a vaga ficou fora dos critérios |
| `etapa` | `salva`, `aplicada`, `entrevista`, `proposta`, `encerrada` ou `null` (fora de Aplicações) |
| `etapa_em`, `triada_em` | `AAAA-MM-DD` da última mudança |
| `resultado` | só em `encerrada`: `nao_aprovado`, `desisti`, `cancelada`, `sem_resposta`, `contratado` |
| `arquivada_em` | vaga arquivada pela limpeza (spec 054): só a ficha curta, fora das listas |
| `analise_status` | `feita`, `sem_analise` (gravada sem IA), `pendente` (adicionada no dashboard, esperando a IA), `sem_dados` |
| `aderencia` | 0–100 (só com IA); faixas: ≥80 forte, 65–79 boa, 50–64 parcial, <50 baixa |
| `nota_sem_descricao` | `true` quando a nota foi dada sem o texto da vaga (Forçar verificar com a descrição indisponível); sai quando a descrição chega, e a vaga volta a `pendente` para a nota nova |
| `resumo`, `encaixe[]`, `lacunas[]`, `alertas[]`, `modelo_trabalho` | análise da IA |
| `senioridade[]`, `senioridade_origem` | análise da IA: `junior`, `pleno`, `senior` (pode ter mais de um; `[]` = não informada), `declarada` pelo anúncio ou `sugerida` pela IA quando o anúncio não diz. Sem esse campo, o dashboard deduz pelo título (Jr, Pl, Sr, Pleno, Sênior, Snr, Mid-level, Intermediate, Semi Senior/SSr como pleno, II, III, Principal). As listas de vagas mostram os níveis abreviados: Jr, Pl, Sr |
| `tipo_emprego[]` | análise da IA: `tempo_integral`, `pj`, `meio_periodo`, `estagio`, `temporario` |
| `moeda` | análise da IA: código da moeda em que a vaga paga (`BRL`, `USD`, `EUR`…), quando a vaga diz |
| `fora_dos_criterios` | análise da IA: motivo que os outros campos não pegam (ex.: exige residência em outro país) |
| `anotacao` | suas anotações |
| `criada_em`, `atualizada_em`, `analisada_em` | carimbos de data |

As análises do perfil (lacunas das vagas, cargos-alvo, plano de estudo e as marcações da prontidão
internacional) ficam em `dash/dados/analises-perfil.json`, ao lado do banco, a última de cada tipo com a data.

A preparação para entrevista fica fora do banco, em `entrevistas/` na raiz (fora do Git): `historias.json`
(o banco de histórias, comum a todas as vagas, gravado só quando a pessoa confirma) e `vaga-<id>.json` (texto
sobre a empresa, resumo, perguntas da IA, simulação e as anotações de cada entrevista). Rotas em
`/api/entrevista/…`, só deste computador.

Uma vaga aparece em Aplicações quando tem `etapa` e é `manual` ou tem `triagem: "seguir"`.

### Tabela `buscas` (um registro por busca)

ID `AAAAMMDD-HHMMSS`. Campos: `data`, `fontes`, `termos`, `janela_horas`, `resumo`
(filtros usados), `consultas`, `brutas`, `excluidas_titulo`, `ja_vistas`, `candidatas`,
`avaliadas`, `fora_criterios`, `com_nota`, `fortes`, `boas`, `parciais`, `baixas`
(buscas antigas têm `somente_remoto`). A página mostra a mais recente.
