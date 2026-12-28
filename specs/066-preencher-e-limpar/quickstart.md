# Validação: spec 066

Na worktree, sem dados pessoais (os testes usam banco e pastas temporários).

1. `python -m unittest discover -s tests` verde.
2. **Limpeza**: banco temporário com vagas de várias idades e etapas; ligar sem confirmar (nada muda); confirmar;
   conferir que só saem as de fora do funil com 15 dias ou mais, com anotação e arquivos apagados.
3. **Leitura**: portal falso, fim de busca há 1 h (nada lido), há 2 h (uma por vez, a mais antiga, intervalo entre
   1 e 5 min); bloqueio para só aquele portal; 404 marca fora do ar; 3 falhas pedem para colar.
4. **Busca perdida**: estado armado ontem, relógio hoje 09:00: uma busca; às 20:00, a do dia; busca atrasada às 18:00
   pula a das 20:00; ligar o agendamento depois do horário não dispara.
5. **De verdade** (branch pessoal, com o OK da pessoa): reiniciar o dashboard, ver a prévia da limpeza antes de
   ligar; ligar "completar" e acompanhar `vagas.py pedidos-linkedin` no dia seguinte.
