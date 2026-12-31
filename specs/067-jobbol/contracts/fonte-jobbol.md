# Contrato: `fontes/jobbol.py`

Segue o contrato de `fontes/__init__.py`.

| Item | Valor |
|---|---|
| `NOME` / `PLATAFORMA` / `AREAS` | `jobbol` / `Jobbol` / `("nacional",)` |
| `MAX_DESCRICOES` | 20 |
| `PAUSA` / `PAUSA_MIN` / `PAUSA_FAIXA` | (5, 10) / 3 / 5; `JOBBOL_PAUSA` |
| Espera | `JOBBOL_ESPERA`, `.cache/jobbol-espera.json` |
| `AGENTE` | o `_comum.AGENTE`, usado também pelo Adicionar Vaga |
| `id_do_link(url)` | `jobbol-<n>` para `https://(www.)jobbol.com.br/vaga/<n>[-slug][?…]` |

Funções: `buscar`, `descrever`, `pausa`, `aviso_pausa(consultas)` (conta `consultas + MAX_DESCRICOES`),
`duracao_espera`, `espera`, `parada`, `ler_lista(pagina)`, `url_lista(consulta)`.

**URL da lista**: `https://www.jobbol.com.br/pesquisa-vagas?cargo=…[&cidade=…&estado=UF][&modalidade=Remota]&sort=data_desc`

**Vaga**: campos comuns; `url` = `https://www.jobbol.com.br/vaga/<n>-<slug>` (sem `?cidade=`), `modelo_trabalho`
conforme o card, `salario` e `tipo` vazios.
