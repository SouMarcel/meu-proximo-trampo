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
  começada desde então; pula se houve busca (manual ou agendada) nas 4 h antes. `estado["armado"]` guarda o horário
  configurado e desde quando: horário anterior a "desde" não gera busca (ligar ou mudar a hora).
- **Motivo**: cobre o dia seguinte e vários dias perdidos com uma busca só (FR-016, FR-017).
- **Efeito**: sai a situação "perdida" da busca agendada; a tolerância de 15 min segue só na retomada.

## R5. Retomada e lote da busca (FR-007a)
- **Decisão**: com "completar" ligado, a busca lê no máximo 3 descrições por portal limitado, com 30 s entre elas, e
  não puxa as pendentes do banco quando é retomada; só há retomada se faltaram páginas de resultado.
- **Desligado**: comportamento de hoje, sem mudança.

## R6. Anúncio fora do ar
- **Decisão**: `_comum.AnuncioForaDoAr(FonteErro)`, levantado por `descrever()` em 404/410.
- **Motivo**: hoje o 404 vira um erro genérico, igual a falha de rede.
- **Regra**: fora do ar marca a vaga e não conta tentativa; outro erro ou texto vazio conta; bloqueio não conta.
  Falha nunca usa `completar_descricao` com texto vazio (ela tira a marca de pendente).

## R7. Seletor da limpeza automática
- **Decisão**: função própria `fora_do_funil(vaga, dias, dia)`: não arquivada, sem etapa, encontrada há `dias` ou
  mais. Inclui vaga manual. Não reaproveita os grupos da limpeza manual.
- **Motivo**: os grupos manuais excluem a vaga manual, contam de outras datas e misturam com o funil (encerradas,
  aplicadas).

## R8. Apagar
- **Decisão**: reaproveitar o arquivamento de `banco.limpar` (backup diário, `apagar_lote` tudo ou nada por vaga),
  com a opção de apagar também a anotação.
- **Atenção**: o backup diário do banco continua sendo feito antes; a prévia não promete recuperação.

## R9. Completar descrições por portal (FR-005)
- **Decisão**: recusar só quando todos os portais com pendência estão em espera; ler os demais.
