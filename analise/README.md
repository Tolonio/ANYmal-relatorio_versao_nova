# Análise consolidada dos experimentos

Tudo o que está em [`../resultados`](../resultados) (rodadas de 24/11/2026 e 15/12/2026, ANYmal d021,
inspeção 2026-05-20 com 169 fotos) junto numa tabela só e plotado.

```bash
python analise/plotar_tudo.py      # regenera dados/ e figuras/ (PNG + PDF) a partir de resultados/
```

## Dados (`dados/`)

| Arquivo | O que é |
|---|---|
| `todas_execucoes.csv` | as 72 execuções das três séries (24/11 com limite, 15/12 com limite, 15/12 sem limite), uma linha por execução, com a coluna `bloco` |
| `resumo_consolidado.csv` | média e desvio padrão por bloco e condição: tamanho, % do original, cada etapa do processamento, transferência, total, vazão, perda de ping, descartes do `tc` |
| `diagnostico_iperf.csv` | vazão, retransmissões e RTT mediano do TCP em cada configuração do diagnóstico de rede de 15/12 |

## Figuras (`figuras/`)

| # | Figura | O que mostra |
|---|---|---|
| 00 | `00_painel_resumo` | os três números principais e o tempo total por condição |
| 01 | `01_tamanho_pacote` | tamanho do pacote e % do original (log) |
| 02 | `02_ganho_roi` | quanto a ROI reduz tamanho e tempo em relação à compressão uniforme da mesma resolução |
| 03 | `03_tempo_entrega_com_e_sem_limite` | processamento + transferência, com o limitador (3 Mbit/s + 167 ms) e sem limite |
| 04 | `04_etapas_processamento` | tradução, compressão, PDF e ZIP em cada condição |
| 05 | `05_tamanho_vs_tempo` | as 54 execuções de 15/12 contra as retas de "só transferência" |
| 06 | `06_vazao_por_execucao` | vazão de cada execução com limitador nas duas rodadas |
| 07 | `07_processamento_rodadas` | processamento em 24/11 × 15/12 (média ± dp) |
| 08 | `08_ping_e_descartes` | perda de ping e descartes do `tc` por condição |
| 09 | `09_serie_temporal_tx` | tráfego saindo do robô a 1 Hz, uma execução por condição |
| 10 | `10_ping_durante_download` | RTT do ping subindo quando a fila enche no download |
| 11 | `11_cpu_por_fase` | CPU média do robô gerando o relatório e durante o download |
| 12 | `12_diagnostico_rede_iperf` | vazão TCP de cada configuração de rede do diagnóstico |
| 13 | `13_diagnostico_rtt_tcp` | RTT do TCP segundo a segundo em cada configuração |

## O que os dados dizem

* **Tamanho:** de 741,5 MB (original) para 4,3 MB (ROI 600/35), 0,6% do original.
* **Entrega no enlace da planta (3 Mbit/s + 167 ms):** 36,9 min com o original; 32 s com 600/35 ou ROI 600/35.
* **ROI × uniforme:** a ROI corta de 11% (600/35) a 34% (1600/85) do tamanho. No tempo total, o ganho só
  aparece em 1200/70 (−11%) e 1600/85 (−22%); em 600/35 e 800/45 a ROI gasta mais tempo de processamento
  do que economiza de transferência (empate).
* **Rede:** a vazão ficou entre 2,71 e 2,86 Mbit/s em todas as 51 execuções com limitador (as duas rodadas). O diagnóstico mostra
  que só o atraso (167 ms) entrega 24 Mbit/s e só a taxa entrega 2,85 Mbit/s: quem manda é a taxa.
* **Processamento:** caiu 24–33% da rodada de 24/11 para a de 15/12 (ex.: 1600/85 de 38,5 s para 28,9 s).
* **CPU:** durante o processamento o robô fica em ~8,4% de CPU em todas as condições, o que bate com um
  núcleo saturado de 12 threads (confirmar com `nproc` no NPC). O processador é single-thread: paralelizar a
  compressão das 169 fotos (por exemplo com `concurrent.futures.ProcessPoolExecutor`) deve reduzir bastante
  o tempo de processamento, que hoje é a maior parte da entrega nas condições pequenas.
