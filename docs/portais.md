# Regras de portais, login e candidatura

Parte das regras de conduta do [`AGENTS.md`](../AGENTS.md), que vale para pessoas e assistentes.
A fonte dos princípios é `.specify/memory/constitution.md`.

- **Respeite os portais**: consultas espaçadas, só o necessário; no Indeed, no LinkedIn, no InfoJobs, no
  Vagas.com, na Nerdin e na EY, só a busca pública, sem login nem a conta da pessoa, parando no primeiro
  bloqueio. Depois de um bloqueio, o portal fica de fora pelo tempo do `<PORTAL>_ESPERA` no `.env` (minutos,
  60 a 2880, padrão 360 = 6 horas; spec 064), e a busca pergunta antes de seguir sem ele (`vagas.py buscar` sai com código 5; repita com
  `--confirmar-espera` só com o OK da pessoa). A pausa de cada portal que lê páginas é ajustável no
  `.env` (`<PORTAL>_PAUSA`, de 3 a 60 s; exemplos em `.env.exemplo`); o Forçar verificar pede a descrição na hora do
  clique, mesmo com o portal em espera (um pedido por clique, sem repetir; a recusa não reinicia a espera; spec 066,
  constituição VI, exceção só do clique da pessoa); os cliques são atendidos um de cada vez, o seguinte quando o anterior
  termina (por 5 minutos depois de uma recusa do portal, nenhum clique faz pedido a ele), com `FORCAR_PAUSA` (0 a 60 s, padrão 5) entre pedidos à IA (specs 056 e 062); a análise automática depois da busca vai lote
  a lote, com `ANALISE_PAUSA` (5 a 120 s, padrão 20), e no limite de uso (429) espera e diminui o lote (spec 062); a nota só sai com a descrição no computador; recusado o pedido
  do clique, a vaga mostra o motivo (spec 057). O JobGether entra só pela API que o
  portal oferece a assistentes de IA; os termos dele proíbem acesso automatizado, e ele vem ligado por padrão por
  decisão registrada (constituição VI, "Termos contrários", spec 030); a página da vaga não é lida, e no bloqueio
  ele fica em espera (`JOBGETHER_PAUSA`, de 2 a 60 s). A FullStack também tem termos que proíbem acesso
  automatizado e não tem API oficial: entra pelos pedidos públicos que a página do portal faz, desligada por padrão
  (spec 040), e no bloqueio fica em espera. O Jobbol (spec 067) tem termos que proíbem bots e não tem API: entra pela
  busca pública, desligado por padrão, só as 20 vagas mais recentes de cada consulta (nunca `/assets/php/`). **Empresas acompanhadas** (spec 042): a página de vagas de
  qualquer empresa (Greenhouse, Lever, Ashby, Teamtailor, o site da EY, que deixou de ser portal, ou a página própria,
  lida pela IA da pessoa só quando muda e só com o texto público dela), um pedido por empresa por busca. **Busca com login** (constituição VI, spec 041): portais que só
  mostram a busca depois do login (o MyGreenhouse Jobs, com termos contrários) ficam em "Portais com login", desligados
  por padrão, com o login feito pela pessoa na janela da ferramenta (`fontes/_sessao.py`); rodam só no botão Buscar da
  página. A busca pelo terminal ou pelo chat os deixa de fora com aviso, e você (assistente) nunca usa essa sessão. O perfil da pessoa não é lido do
  LinkedIn, só dos arquivos que ela baixa. Um link de post colado no Adicionar Vaga é uma consulta
  pontual à versão pública do post (`fontes/post.py`), sem login, que para no primeiro bloqueio e não
  mexe na espera da busca. **Conta conectada** (constituição VI): o botão "Atualizar candidaturas" lê
  a área logada da Gupy, do Indeed e da Nerdin numa janela do navegador só da ferramenta (`navegador.py`,
  `contas/`), com o login feito pela pessoa; só leitura, só no clique, e a proposta só é gravada com
  a marcação dela. Nunca peça nem digite senha; nunca clique em botões dos portais. O LinkedIn
  fica desativado. **Colar e-mail** (spec 063, `dash/colar_email.py`): no mesmo diálogo, a pessoa cola o corpo
  dos e-mails de andamento; a ferramenta propõe a mudança de etapa (nunca para trás; etapa igual vira "só anotar")
  e, ao aplicar o marcado, acrescenta às Anotações a data, o tipo e o trecho; o texto não é guardado, e a caixa de
  e-mail nunca é acessada. A Nerdin, com termos contrários, entra por decisão registrada (spec 059): só a página
  "Minhas candidaturas", lida pelo HTML. **Candidatura assistida** (constituição VI, spec 027): desligada por padrão e ligada
  vaga a vaga pela pessoa, com o aviso de risco; no detalhe da vaga, "Candidatar com ajuda" preenche campos do formulário na janela da ferramenta
  (`candidatura/`), só em domínio liberado (Indeed e LinkedIn bloqueados pelos termos), com
  o que ela sabe (respostas que a pessoa já deu, em `dash/dados/respostas_formulario.json`, e o perfil) e
  pergunta o resto; na pergunta aberta, a pessoa escreve um relato, que a IA transforma na resposta e que fica em
  `dash/dados/relatos.json` (spec 035): o relato vale como fato confirmado só nos pedidos sobre a vaga em que foi escrito
  (`PY relatos.py lista --vaga ID`); nos outros, a base é só o `perfil.md` (constituição IV, 5.6.0). Entra no
  `perfil.md` quando a pessoa clica em Incorporar (spec 060: o que não diverge entra direto, com Desfazer; o que
  diverge vai para Conflitos; `PY revisao_perfil.py mostra relatos`); o login guardado por ela no `.env` só é digitado na página de login
  do portal. Você (assistente) não usa esse recurso pela pessoa nem lê a credencial do `.env`.
