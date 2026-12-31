# Feature Specification: Preencher o que falta, busca perdida e limpeza semanal

**Feature Branch**: `066-preencher-e-limpar` (worktree saída da `master`; testada na branch pessoal antes da `master`)

**Created**: 2026-12-28

**Status**: Draft

**Input**: User description: "No agendamento preciso que seja possível 1x ao dia para a pesquisa de novas vagas; durante o
dia o sistema precisa pegar as informações que faltam nas vagas ainda sem nota. Vagas com mais de 15 dias que não foram
selecionadas para aplicar devem ser removidas do painel."

## Contexto

A busca diária já existe (spec 064), mas:

- Ela só roda se o dashboard estiver aberto no horário; perdido o horário, o dia fica sem busca.
- As descrições que faltam só são lidas na busca, na retomada depois de um bloqueio ou no botão "Completar
  descrições". No LinkedIn, os três últimos bloqueios por excesso de pedidos vieram depois de 3 a 11 leituras com
  cerca de 10 s entre elas (o ritmo ser a causa é uma hipótese, a medir). O botão não marca nova tentativa. A fila começa pelas vagas mais recentes, e as antigas vão ficando sem texto e,
  por isso, sem nota.
- A limpeza (spec 054) é manual, e o painel acumula vagas antigas que a pessoa não vai usar.

**Termo usado aqui**: *funil* é o quadro Aplicações. Vaga **no funil** é a que tem etapa (salva, aplicada, entrevista,
proposta ou encerrada). As demais estão **fora do funil**.

## Clarifications

### Session 2026-12-28

- Q: Se o dashboard estiver fechado no horário, a busca roda quando ele abrir? → A: Sim, inclusive no dia seguinte.
- Q: Com que frequência a limpeza roda sozinha, sem pedir confirmação a cada vez? → A: 1 vez por semana; se não
  executar, fica para a próxima vez que for possível.
- Q: Vaga fora do funil que tem currículo, carta ou anotação continua no painel depois de 15 dias? → A: Não. Tudo o que
  não está no funil é removido; o que está no funil a própria pessoa mantém.
- Q: O que fica da vaga removida pela limpeza automática? → A: Nem anotação, nem currículo, nem carta: tudo sai junto,
  para não sobrar arquivo sem uso.
- Q: Qual o ritmo da leitura das descrições? → A: Esperar 2 horas depois da busca de vagas; depois, mais rápido: uma
  leitura por vez, em intervalos aleatórios de até 5 minutos.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - As vagas sem nota se completam durante o dia (Priority: P1)

Na aba Agendamento, a pessoa marca "Completar o que falta durante o dia". Com o dashboard aberto, a ferramenta lê aos
poucos as descrições que faltam e manda essas vagas para a nota, sem clique.

**Why this priority**: é o problema que motivou o pedido: vaga sem descrição não ganha nota e não serve para decidir.

**Independent Test**: com um portal falso e relógio falso, ter 10 vagas sem descrição e avançar o dia; todas ganham
texto e entram na fila da nota, uma a uma, sem busca nova.

**Acceptance Scenarios**:

1. **Given** vagas sem descrição, a opção marcada e a última busca encerrada há 2 horas ou mais, **When** o intervalo
   sorteado (de 1 a 5 minutos) vence, **Then** é lida uma vaga do portal, a mais antiga, e ela entra na fila da nota.
2. **Given** um portal bloqueia numa leitura, **When** isso acontece, **Then** ele fica em espera pelo tempo configurado e
   os outros portais continuam sendo lidos.
3. **Given** uma vaga falhou 3 vezes, com pelo menos 2 horas entre elas, **When** chega a próxima leitura, **Then** ela não é mais
   tentada e a página pede para colar a descrição.
4. **Given** uma vaga com descrição e sem nota, **When** chega a vez dela, **Then** ela é mandada para a nota.
5. **Given** uma busca que terminou há menos de 2 horas, **When** há vagas sem descrição, **Then** nenhuma é lida até
   completar as 2 horas.
6. **Given** a opção desmarcada, **When** passa o dia, **Then** nenhum pedido é feito por conta própria.

---

### User Story 2 - A limpeza roda sozinha uma vez por semana (Priority: P2)

A pessoa liga a limpeza automática. Antes de ligar, vê quantas vagas sairiam agora e confirma. A partir daí, uma vez por
semana, as vagas fora do funil com 15 dias ou mais saem do painel.

**Why this priority**: tira o acúmulo e evita gastar pedidos aos portais e à IA com vagas que vão sair.

**Independent Test**: com vagas de várias idades e situações e relógio falso, ligar a limpeza e conferir que só saem as
de fora do funil com 15 dias ou mais.

**Acceptance Scenarios**:

1. **Given** vaga pendente, fora dos critérios ou visitada encontrada há 15 dias ou mais, **When** a limpeza roda,
   **Then** ela sai do painel, com ou sem nota.
2. **Given** uma vaga dessas com currículo, carta ou anotação, **When** a limpeza roda, **Then** ela também sai: a
   anotação e os currículos, cartas e respostas dela são apagados.
3. **Given** vaga em qualquer etapa do funil, **When** a limpeza roda, **Then** nada muda nela, qualquer que seja a
   idade.
4. **Given** o dashboard fechado no dia da limpeza, **When** ele abre, **Then** a limpeza roda uma vez.
5. **Given** uma vaga removida, **When** uma busca a encontra de novo, **Then** ela não volta como vaga nova.
6. **Given** a pessoa ligando a limpeza, **When** ela não confirma a prévia, **Then** a limpeza continua desligada.

---

### User Story 3 - A busca perdida roda quando o dashboard abre (Priority: P3)

Com a busca agendada ligada, se o dashboard estava fechado no horário, a busca roda assim que ele abrir.

**Why this priority**: a busca diária já existe; aqui só deixa de se perder.

**Independent Test**: agendar 20:00, abrir o dashboard no dia seguinte às 09:00 e ver a busca começar; a das 20:00 desse
dia continua marcada.

**Acceptance Scenarios**:

1. **Given** o horário das 20:00 perdido, **When** o dashboard abre no dia seguinte às 09:00, **Then** a busca roda uma
   vez, marcada como atrasada.
2. **Given** vários dias perdidos, **When** o dashboard abre, **Then** roda uma busca só.
3. **Given** uma busca à mão feita depois do horário perdido, **When** o dashboard confere, **Then** não há busca
   atrasada.
4. **Given** a busca atrasada rodou às 18:00, **When** chega 20:00, **Then** a agendada do dia é pulada, pela mesma
   regra das 4 horas que vale para a busca à mão.

### Edge Cases

- Sem IA ligada ou com o limite de uso da IA atingido: as descrições são gravadas, e a nota espera.
- Portal que não permite ler a página da vaga (JobGether): nunca é lido; a página pede para colar a descrição.
- Portais com login: ficam de fora das leituras automáticas, como já ficam da busca agendada.
- Anúncio que saiu do ar: a vaga deixa de ser tentada.
- Ao abrir o dashboard com limpeza e busca atrasadas: primeiro a limpeza, depois a busca e, 2 horas depois dela, as leituras.
- Busca, leitura de descrições e limpeza nunca rodam ao mesmo tempo.
- Vaga adicionada à mão e fora do funil: vale a mesma regra de 15 dias (a limpeza manual de hoje não a alcança).
- Funil com vagas antigas sem descrição (por exemplo, encerradas): as leituras automáticas não as tocam; a manutenção é da pessoa.

## Requirements *(mandatory)*

### Functional Requirements

**Preenchimento durante o dia**

- **FR-001**: A aba Agendamento MUST ter a opção "Completar o que falta durante o dia", desligada por padrão.
- **FR-002**: Com a opção ligada e o dashboard aberto, a ferramenta MUST esperar 2 horas depois do fim de cada busca de
  vagas (agendada, atrasada, à mão ou retomada; o horário MUST sobreviver ao reinício do dashboard). Passada a espera,
  MUST ler uma descrição por vez em cada portal, da vaga mais antiga para a mais recente, com intervalo aleatório de 1
  a 5 minutos entre duas leituras do mesmo portal.
- **FR-003**: Entram nas leituras automáticas as vagas não arquivadas, fora do funil e pendentes de decisão,
  que estejam sem nota: sem descrição (se o portal permite ler) ou com descrição e sem nota. Vaga do funil e vaga fora
  dos critérios MUST NOT ser lidas. Com a limpeza automática ligada, vaga que já atingiu a idade de remoção também não.
- **FR-004**: Se a pausa configurada do portal for maior que o intervalo sorteado, MUST valer a pausa do portal.
- **FR-005**: No bloqueio, o portal MUST ficar em espera pelo tempo configurado, sem afetar os outros. O botão
  "Completar descrições" MUST seguir a mesma regra (hoje um portal em espera trava todos).
- **FR-006**: Depois de 3 tentativas sem texto, com pelo menos 2 horas entre elas, a vaga MUST sair da fila e a página MUST pedir
  para colar a descrição. Bloqueio do portal não conta como tentativa. Anúncio que o portal confirma ter saído do ar
  MUST ser marcado como "anúncio fora do ar", sem nova tentativa e sem pedido para colar.
- **FR-007**: As vagas que ganharem descrição MUST entrar na análise automática, com as regras de ritmo que já existem.
- **FR-007a**: Com a opção ligada, as descrições pendentes dos portais que limitam a leitura MUST ser lidas só pelas
  leituras automáticas e pela busca: a retomada depois de bloqueio passa a cobrir apenas as páginas de resultado não lidas, e a busca
  lê no máximo 3 por portal, com pelo menos 30 s entre elas, deixando o resto para depois da espera.
- **FR-008**: A página MUST mostrar quantas vagas ainda esperam, quando foi a última leitura e a próxima, o que foi lido no dia e os portais
  em espera.

**Limpeza automática**

- **FR-009**: A limpeza automática MUST ser desligada por padrão e só ligada depois de a pessoa ver a prévia (quantas
  vagas sairiam e quantas delas têm currículo, carta ou anotação) e confirmar. A prévia MUST avisar que descrição, anotação,
  currículos, cartas e respostas dessas vagas serão apagados sem volta, agora e nas próximas semanas.
- **FR-010**: Ligada, ela MUST rodar uma vez a cada 7 dias; perdido o dia, MUST rodar na próxima vez que o dashboard
  estiver aberto e livre, uma vez só.
- **FR-011**: Ela MUST remover do painel toda vaga fora do funil encontrada há 15 dias ou mais (o número de dias é
  ajustável), com ou sem nota e com ou sem currículo, carta ou anotação.
- **FR-012**: Ela MUST NOT alterar vaga que está no funil.
- **FR-013**: Remover é arquivar (ficha curta), para a vaga não voltar na busca. A limpeza automática MUST apagar a
  anotação e os arquivos de currículo, carta e respostas da vaga, seguindo as regras de apagar documentos já existentes
  (spec 061): a ficha guarda só quantos havia e quando foram apagados; se um arquivo não puder ser apagado, a vaga fica
  para a próxima limpeza, sem impedir as outras. Relatos, memória de respostas, dados de contato e currículos sem vaga
  MUST NOT ser apagados.
- **FR-014**: A página MUST mostrar a data da última limpeza, quantas vagas saíram e a data da próxima.
- **FR-015**: A limpeza manual que já existe MUST continuar como está (ela já apaga os arquivos e mantém a anotação).

**Busca perdida**

- **FR-016**: Com a busca agendada ligada, o horário perdido MUST gerar uma única busca quando o dashboard abrir, se não
  houve busca depois dele. Retomada e
  "Completar descrições" não contam como busca. Ligar o agendamento, ou mudar o horário para um já passado, MUST NOT
  gerar busca atrasada.
- **FR-017**: A busca agendada MUST ser pulada se houve uma busca (à mão ou atrasada) nas 4 horas antes do horário.

**Geral**

- **FR-018**: As opções MUST ficar na configuração e poder ser vistas e mudadas também por comando, para quem usa o
  terminal.
- **FR-019**: A documentação (README, AGENTS.md, `dash/API.md` e a skill de busca) MUST descrever o que muda,
  inclusive que a limpeza automática, depois de ligada, não pede confirmação a cada vez.

### Key Entities

- **Preferências do agendamento**: busca diária e horário (já existem), completar durante o dia, limpeza automática e
  número de dias.
- **Leitura automática**: fim da última busca, próxima leitura por portal, vagas lidas, falhas e bloqueios.
- **Tentativas da vaga**: quantas leituras falharam.
- **Última limpeza**: data e quantidade removida.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Com o dashboard aberto e sem bloqueio, 20 vagas pendentes de um portal ganham descrição em até 2 horas
  depois do fim da espera, sem nenhum clique.
- **SC-002**: Depois de uma semana de uso, nenhuma vaga fora do funil que possa ser lida e tenha mais de 48 horas
  continua sem descrição, salvo portal em espera, anúncio fora do ar ou vaga que espera o texto colado.
- **SC-003**: Depois de cada limpeza, nenhuma vaga fora do funil com 15 dias ou mais fica no painel.
- **SC-004**: Nenhuma vaga do funil é alterada pela limpeza.
- **SC-005**: Todo dia em que o dashboard é aberto depois de um horário perdido recebe uma busca, sem clique.

## Assumptions

- A idade conta da data em que a vaga foi encontrada (a limpeza manual conta, em parte dos grupos, da data da
  decisão). Com a limpeza semanal, uma vaga pode ficar até cerca de 22 dias.
- O ritmo (2 horas, 1 a 5 minutos, 3 tentativas) é fixo nesta versão. São cerca de 20 leituras por hora em cada
  portal, só enquanto houver vaga pendente; se o LinkedIn continuar bloqueando, o ritmo é revisto.
- A retomada depois de bloqueio (spec 064) continua sem rodar atrasada. Com a opção de completar desligada, ela
  continua como hoje.
- A busca atrasada passa a valer para todos que usam a busca agendada (muda a decisão de 27/11 da spec 064).
- Nada roda com o dashboard fechado; a ferramenta não instala serviço no sistema.
- A parte visual é feita no front React (branch `frontend-react`), depois do contrato em `dash/API.md`.
- O plano confere a constituição (consultas espaçadas aos portais e confirmação antes de apagar) e, se preciso, propõe
  a emenda.

## Ajuste de 28/12: Forçar verificar pede na hora

Decisão da pessoa: o Forçar verificar ignora qualquer prazo e pede a descrição no instante do clique (portal em
espera, pausa, busca ou fila). Um pedido por clique, sem repetição; a recusa não reinicia a espera que já valia
(escolha do assistente, a confirmar) e aparece na vaga. Substitui, para o clique, o "aguardando" das specs 056/057.

## Ajuste de 28/12: lixeira em todos os cartões

Pedido da pessoa: botão de lixeira no canto inferior direito de todo cartão de vaga. A vaga sai de qualquer lugar e
fica só o necessário para não voltar numa busca. Com confirmação, porque não dá para desfazer.

## Ajuste de 29/12: um clique de cada vez

Pedido da pessoa: o segundo clique em Forçar verificar não roda junto; começa quando a verificação anterior termina
(nota, falha ou aguardando), e o cartão avisa que está na fila. O primeiro continua saindo na hora. Com isso, cada
clique é um pedido próprio à IA; o grupo de até 3 (spec 062) vale para as vagas que voltam de aguardando.

## Ajuste de 30/12: recusa dispensa a fila

Pedido da pessoa: depois de uma recusa do portal, os cliques que já esperavam na fila por descrição dele não fazem
pedido; a vaga mostra que não foi pedida e oferece colar a descrição. Vaga com descrição ou de outro portal segue
normal, e um clique novo, depois da recusa, pede de novo.

## Ajuste de 31/12: 5 minutos sem pedido depois da recusa

Pedido da pessoa: a recusa a um clique segura também os cliques novos. Por 5 minutos, nenhum clique pede descrição
àquele portal (substitui a regra de 30/12, que valia só para os que já estavam na fila); a vaga mostra a partir de que
horas dá para clicar de novo e oferece colar a descrição.
