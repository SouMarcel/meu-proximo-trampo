# Data model: spec 066

## config.json
- `agendamento.completar`: bool, padrão `false`.
- `limpeza_automatica`: `{"ligada": false, "dias": 15}` (dias de 1 a 365), chave própria (R14).

## Vaga (campos novos, todos opcionais)
| Campo | Tipo | Regra |
|---|---|---|
| `leitura_tentativas` | int | soma em erro ou texto vazio; 3 tira da fila e pede para colar |
| `leitura_tentada_em` | ISO | nova tentativa só 2 h depois |
| `fora_do_ar_em` | ISO | anúncio saiu do ar: nunca mais é lida |

`colar_descricao` e `completar_descricao` com texto apagam os três.

Estados de uma vaga sem texto: na fila → (texto) pronta para nota; (3 falhas) pede para colar; (404/410) fora do ar.

## Entra na fila de leitura
Não arquivada, sem etapa, triagem pendente, sem descrição, portal com `descrever()` e sem login, ligado nas fontes,
fora de espera, `leitura_tentativas` menor que 3 e sem `fora_do_ar_em`; com a limpeza automática ligada, idade menor que o limite. Ordem: a mais antiga primeiro.

## `.cache/leituras.json`
`{"proxima": {portal: ISO}, "hoje": {"dia": "...", "lidas": {portal: n}}, "ultima": ISO, "limpeza": {"em": ISO, "removidas": n, "nao_removidas": n}, "analise_pedida": ISO}`
Arquivo apagado ou quebrado: começa do zero (a limpeza roda de novo, sem efeito sobre o já removido).

## `.cache/agendamento.json` (acrescenta)
`armado`: `{"horario": "HH:MM", "desde": ISO}`; `slot`: último horário devido já tratado, no lugar de `dia`.

## Ficha arquivada pela limpeza automática
A ficha curta de hoje, sem `anotacao`; documentos viram `documentos_apagados` (spec 061).
