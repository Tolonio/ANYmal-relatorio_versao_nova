# Resultados dos experimentos

Dados brutos e resumos dos experimentos de tempo de entrega do relatório da inspeção
**2026-05-20** (169 fotos), feitos com o ANYmal d021 e o notebook do laboratório.

| Pasta | Rodada | O que tem |
|---|---|---|
| [`2026-11-24_exp_2026-05-20/`](2026-11-24_exp_2026-05-20/) | 24/11/2026 | 6 condições × 3 repetições com o limitador novo (só para o notebook): `600/35 800/45 1200/70 1600/85 roi:1200/70 roi:1600/85` |
| [`2026-12-15_1527/`](2026-12-15_1527/) | 15/12/2026 | diagnóstico de rede + 9 condições × 3 com o limitador novo + as mesmas 9 × 3 sem limite |

## Rodada de 15/12/2026 (a completa)

* **[`resumo_geral.md`](2026-12-15_1527/resumo_geral.md)**: tabela de cada bloco
  (tamanho, processamento, transferência, total, Mbit/s).
* **[`metodologia.md`](2026-12-15_1527/metodologia.md)**: como a rede foi limitada, com os
  comandos `tc` exatos e a justificativa da troca do limitador.
* `destino/` e `sem_limite/`: `medicoes.csv` (uma linha por execução), `resumo.csv`
  (média e desvio por condição), `parametros.json` e `coletor/` (CSV a 1 Hz do robô
  durante cada execução: CPU, RAM, rede, pacotes, ping, descartes do `tc`).
* `diagnostico_20261215_192646/` e `diagnostico_analise.txt`: iperf3, ping, `tc`,
  `ss` e `tcpdump` em cada configuração de rede (sem limite, limitador do artigo, só
  taxa, só atraso, fila 1000, sem TSO, limitador novo).
* `tc/`: o que estava aplicado no robô antes e depois de cada bloco, com contadores, e o
  ping de cada bloco.
* `log.txt`: a saída completa do `rede/rodar_tudo.sh`.
* **[`artigo/`](2026-12-15_1527/artigo/)**: as figuras (PDF e PNG) e a tabela usadas no
  artigo, o script que as gera (`fig.py`) e o texto LaTeX da subseção "New experiments".

### Principais números (média de 3 execuções, com o limitador)

| Condição | Pacote (MB) | Processamento | Transferência | Total | Mbit/s |
|---|---|---|---|---|---|
| original | 741,50 | 6,9 s | 36,7 min | 36,9 min | 2,82 |
| 1600/85 | 57,34 | 28,9 s | 2,8 min | 3,4 min | 2,83 |
| roi:1600/85 | 37,61 | 42,7 s | 1,9 min | 2,6 min | 2,83 |
| 1200/70 | 24,77 | 27,5 s | 73,6 s | 1,7 min | 2,82 |
| roi:1200/70 | 18,30 | 35,9 s | 54,5 s | 1,5 min | 2,82 |
| 800/45 | 8,76 | 14,7 s | 26,3 s | 44 s | 2,80 |
| roi:800/45 | 7,53 | 18,5 s | 22,8 s | 44 s | 2,77 |
| 600/35 | 4,85 | 14,3 s | 14,9 s | 32 s | 2,74 |
| roi:600/35 | 4,32 | 16,6 s | 13,2 s | 32 s | 2,74 |

* A vazão ficou entre 2,74 e 2,84 Mbit/s nas 27 execuções; ping de 167,5 ms com a rede parada.
* Sem limite, o processamento é praticamente o mesmo (o limitador só afeta a transferência),
  e o `original` sai em 74 s (~94 Mbit/s).
* Os pings perdidos durante os downloads (9 a 32%) vêm da fila de 140 pacotes cheia; o
  `tc` descartou só ~0,1% dos pacotes e a vazão ficou no teto.
* No dia o robô estava parado, então o tráfego interno (NPC → LPC) era quase nulo.
