# Contrato: acréscimos à spec 066 (vai para dash/API.md)

## GET /api/agendamento (campos novos)
- `completar`: bool
- `leituras`: `{"pendentes": n, "ultima": ISO|null, "proxima": ISO|null, "lidas_hoje": n, "espera": [{"portal","ate","motivo"}]}`
- `limpeza_automatica`: `{"ligada", "dias", "ultima": {"em","removidas","nao_removidas"}|null, "proxima": ISO|null}`

## PUT /api/agendamento
Aceita `completar` (bool). Campo ausente não muda.

## GET /api/limpeza/automatica/previa?dias=N
`{"total", "com_documentos", "com_anotacao"}`. Não grava.

## PUT /api/limpeza/automatica  (só no computador da ferramenta)
`{"ligada": bool, "dias": N, "confirmar": true}`. Ligar ou mudar os dias sem `confirmar` responde 409 com a prévia.
Desligar não pede confirmação.
`PUT /api/limpeza` (manual) não lê nem altera a preferência automática. A primeira limpeza roda logo após confirmar.

## Vaga
Campos `leitura_tentativas`, `fora_do_ar_em`; a página mostra "cole a descrição" (3 tentativas ou portal sem
leitura) e "anúncio fora do ar".

## Terminal
`vagas.py agendamento --completar sim|nao` e `--limpeza-automatica sim|nao [--dias N] [--confirmar]`
(sem `--confirmar`, `sim` mostra a prévia e não grava).
