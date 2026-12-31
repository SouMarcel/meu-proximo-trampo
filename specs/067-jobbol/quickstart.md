# Quickstart: validar o Jobbol

1. **Sem rede**: `python -m unittest discover -s tests` passa inteiro.
2. **Desligado**: com a configuração sem `jobbol`, `vagas.py buscar` não fala com o portal.
3. **Busca real pequena**: `PY vagas.py buscar --fontes jobbol` com um cargo. Conferir: vagas com etiqueta "Jobbol",
   datas certas e descrição; a consulta do país (sem cidade nem modalidade) traz vagas, o que a pesquisa não testou.
4. **Adicionar Vaga**: colar um link `jobbol.com.br/vaga/…` de uma vaga já achada: não duplica.
5. **Painel**: o Jobbol aparece desligado, com os termos.
6. **Candidatura assistida**: numa vaga do Jobbol, fica bloqueada com o motivo.
