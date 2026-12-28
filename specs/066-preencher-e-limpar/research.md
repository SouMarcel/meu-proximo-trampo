# Research: spec 066

## R1. Onde rodar
- **Decisão**: no `tick` do `Agendador` (a cada 30 s), na ordem limpeza, busca, leitura; no máximo uma leitura por
  portal por olhada.
- **Motivo**: já existe, já sabe quando há busca (`ocupado()`); uma leitura dura segundos.
- **Descartado**: thread própria para leituras (mais concorrência a controlar).

## R2. As 2 horas depois da busca
- **Decisão**: maior `fim` de `.cache/buscas-historico.json`, de qualquer origem.
- **Motivo**: já é persistido e inclui terminal e chat. "Completar descrições" não entra no histórico.
- **Descartado**: marcar o horário em arquivo novo (duas fontes da mesma informação).

## R3. Intervalo sorteado
- **Decisão**: `max(sorteio(60, 300) s, pausa configurada do portal)`; a próxima hora de cada portal fica em
  `.cache/leituras.json`.

## R4. Busca perdida
- **Decisão**: o "horário devido" passa a ser o último horário que já passou (hoje ou ontem). Roda se não houve busca
  começada desde então; pula se houve busca (manual ou agendada) nas 4 h antes; retomada não conta. `estado["slot"]`
  **substitui** `estado["dia"]` em `decidir_agendada`, `proxima_agendada`, `_tentar` e `_devida`: a busca atrasada das
  09:00 não pode cancelar a das 20:00. `estado["armado"]` guarda o horário configurado e desde quando (sem ele, vale
  "agora"): horário anterior a "desde" não gera busca.
- **Motivo**: cobre o dia seguinte e vários dias perdidos com uma busca só (FR-016, FR-017).
- **Efeito**: sai a situação "perdida" da busca agendada; a tolerância de 15 min segue só na retomada.

## R5. Retomada e lote da busca (FR-007a)
- **Decisão**: com "completar" ligado, a busca lê no máximo 3 descrições por portal limitado, com 30 s entre elas, e
  não puxa as pendentes do banco quando é retomada; só há retomada se faltaram páginas de resultado.
- O botão "Completar descrições" segue o mesmo lote (3 por portal, 30 s): foi ele que bloqueou o LinkedIn em 27/12.
- **Desligado**: comportamento de hoje, sem mudança (fora R6 e R9).

## R6. Anúncio fora do ar
- **Decisão**: `_comum.AnuncioForaDoAr(FonteErro)`, levantado por `descrever()` em 404/410.
- **Motivo**: hoje o 404 vira um erro genérico, igual a falha de rede.
- **Regra**: fora do ar marca a vaga e não conta tentativa; outro erro ou texto vazio conta; bloqueio não conta.
  Falha nunca usa `completar_descricao` com texto vazio (ela tira a marca de pendente).
- Vale para os quatro caminhos: leitura automática, busca (`ler_descricoes`), "Completar descrições" e Forçar
  (`descrever_uma`). `pendentes_de_descricao` pula vaga fora do ar, com 3 falhas ou já na idade de limpeza.

## R7. Seletor da limpeza automática
- **Decisão**: função própria `fora_do_funil(vaga, dias, dia)`: não arquivada, sem etapa, encontrada há `dias` ou
  mais. Inclui vaga manual. Não reaproveita os grupos da limpeza manual.
- **Motivo**: os grupos manuais excluem a vaga manual, contam de outras datas e misturam com o funil (encerradas,
  aplicadas).

## R8. Apagar
- **Decisão**: reaproveitar o arquivamento de `banco.limpar` (backup diário, `apagar_lote` tudo ou nada por vaga),
  com a opção de apagar também a anotação. A parte que arquiva **uma** vaga é extraída: `limpar` reaplica os grupos
  manuais e não serve aqui.
- A vaga é relida logo antes de apagar; se ganhou etapa no meio do caminho, fica.
- A execução é registrada mesmo com falhas (para não repetir a cada 30 s). A primeira roda logo após a confirmação.
- **Atenção**: o backup diário do banco continua sendo feito antes; a prévia não promete recuperação.

## R9. Completar descrições por portal (FR-005)
- **Decisão**: recusar só quando todos os portais com pendência estão em espera; ler os demais.

## R10. Bloqueio visto pela leitura automática
- **Problema**: `parada()` também olha um estado em memória que só `_comum.esquecer()` limpa; num dashboard aberto, o
  primeiro bloqueio pararia as leituras para sempre. Nerdin e Startup Jobs não têm espera gravada.
- **Decisão**: com `_LEITURA` na mão e sem busca rodando, `esquecer()` antes de cada leitura; `parada()` é conferida
  antes e depois, e bloqueio nunca conta tentativa. No bloqueio, `proxima[portal]` vai para o fim da espera do portal
  ou, se ele não tem espera gravada, 6 h depois (constituição VI).

## R11. Sobreposição
- A leitura segura `_LEITURA`; a fase de descrições da busca (página e terminal) passa a pegar a mesma trava.
- `proxima[portal]` é gravada **antes** do pedido: queda ou reinício não dispara outra leitura na hora.

## R12. Vagas com texto e sem nota
- O tick chama `analise.FILA.pedir()` quando há vaga elegível que `precisa()` de nota, no máximo a cada 30 min, sem
  passar por cima da espera do limite da IA (429).

## R13. Medição
- A leitura automática entra no registro do LinkedIn com origem própria (`leitura`), para `pedidos-linkedin` mostrar
  se o ritmo de 1 a 5 min funciona.

## R14. Onde guardar a preferência da limpeza
- **Decisão**: chave própria `limpeza_automatica` no `config.json`.
- **Motivo**: `salvar_limpeza` regrava o bloco `limpeza` só com os grupos conhecidos; dentro dele, salvar a aba Limpeza
  apagaria a preferência. Assim `PUT /api/limpeza` não toca nela nem consegue ligá-la sem `confirmar`.
