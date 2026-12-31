# ANYmal: compilação dos experimentos de entrega do relatório

Dados do repositório `Tolonio/ANYmal-relatorio_versao_nova` (inspeção 2026-05-20, 169 fotos): 72 execuções em três blocos e 11.325 leituras de um por segundo feitas no robô. Os repositórios `servidor_anymal` e `Anymal-Tradu-o` só têm código, sem medições.

## Resultados

| Condição | Pacote (MiB) | Processamento (s) | Transferência (s) | Total com limite, 15/12 | Ganho sobre o original | Total com limite, 24/11 | Total sem limite, 15/12 |
|---|---|---|---|---|---|---|---|
| Original | 741,50 | 6,9 | 2204,9 | 2215,5 s | 1,0× | – | 74,3 s |
| 1600/85 | 57,34 | 28,9 | 169,9 | 201,8 s | 11,0× | 211,0 s | 36,7 s |
| ROI 1600/85 | 37,61 | 42,7 | 111,6 | 157,0 s | 14,1× | 171,3 s | 47,4 s |
| 1200/70 | 24,77 | 27,5 | 73,6 | 104,1 s | 21,3× | 112,6 s | 30,5 s |
| ROI 1200/70 | 18,30 | 35,9 | 54,5 | 92,9 s | 23,8× | 106,7 s | 39,6 s |
| 800/45 | 8,76 | 14,7 | 26,3 | 43,7 s | 50,8× | 50,9 s | 15,9 s |
| ROI 800/45 | 7,53 | 18,5 | 22,8 | 44,3 s | 50,0× | – | 19,9 s |
| 600/35 | 4,85 | 14,3 | 14,9 | 32,3 s | 68,6× | 39,1 s | 15,1 s |
| ROI 600/35 | 4,32 | 16,6 | 13,2 | 32,0 s | 69,2× | – | 17,6 s |

Médias de três execuções. "Com limite" é o enlace da planta emulado: 3 Mbit/s e 167 ms. Processamento e transferência são os de 15/12 com limite.

### Tamanho e tempo de entrega

![Tamanho e entrega](figuras/fig1_tamanho_e_entrega.png)

O pacote cai de 741,5 para 4,3 MiB e a entrega, de 36,9 min para 32 s. Em 600/35 e 800/45, processar pesa tanto quanto transferir.

### Ganho da ROI

![Ganho da ROI](figuras/fig2_ganho_roi.png)

A ROI reduz o pacote em todas as configurações (11% a 34%). O tempo total só cai em 1200/70 (−11%) e 1600/85 (−22%). Em 24/11, com o robô carregado, o ganho foi menor: −5% e −19%.

### Etapas do processamento

![Etapas do processamento](figuras/fig3_etapas_processamento.png)

A compressão das fotos domina; o PDF fica perto de 5,5 s em qualquer configuração comprimida.

### Carga do robô

![Carga do robô](figuras/fig4_carga_do_robo.png)

Em 24/11 a CPU estava em 41,5% durante o processamento, com 142 Mbit/s saindo da interface; em 15/12, 8,4% e quase nenhum tráfego. O processamento foi 1,32 a 1,49 vez mais lento em 24/11, inclusive na geração do PDF. A carga é a explicação mais provável, mas não foi isolada num teste próprio.

### Tempo contra tamanho e vazão

![Tempo e vazão](figuras/fig5_tempo_e_vazao.png)

Nas 45 execuções limitadas, a vazão ficou entre 2,71 e 2,86 Mbit/s.

### Fila e pings durante o download

![Download e ping](figuras/fig6_download_e_ping.png)

O download enche a fila de 140 pacotes: o ping passa de 167 ms para perto de 900 ms e parte se perde, sem derrubar a vazão.

### Diagnóstico da rede

![Diagnóstico de rede](figuras/fig7_diagnostico_rede.png)

Com o robô parado, o limitador do artigo e o novo dão a mesma vazão (2,81 Mbit/s). A queda para 0,08 Mbit/s, citada no artigo, aconteceu com tráfego interno, em 24/11. Os dados brutos desse diagnóstico de 24/11 não estão no repositório.

## O que corrigir no artigo e no repositório

1. **Faixa de vazão.** O texto diz "2.74 to 2.84 Mbit/s in all 27 runs". A faixa por execução é 2,71 a 2,86 (90% a 95% do nominal), e 6 das 27 ficam fora do intervalo escrito.
2. **Unidade.** Os valores em "MB" são MiB. O original tem 741,5 MiB, ou 777,5 MB. Como a vazão está em Mbit/s decimal, convém escrever MiB ou converter.
3. **Tempos de 15/12 são de robô parado.** Com o robô carregado, o total em 600/35 foi de 39,1 s, e não 32,3 s. Vale declarar isso como limitação.
4. **Contagem de execuções.** O README do branch `analise-graficos` fala em 51 execuções com limitador; são 45 (18 + 27).
5. **Fotos anotadas.** O texto soma 99 RGB e 25 térmicas (124), mas 2 das 124 imagens exportadas não têm marcação; 122 usaram ROI.

## Limites dos dados

- São três execuções por condição e uma única inspeção.
- As medidas de qualidade de imagem (SSIM, PSNR) não estão no repositório, só os scripts que as calculam. Por isso não há gráfico de qualidade.
- O teste de rede sem TSO falhou (servidor iperf3 ocupado). O diagnóstico automático registra 0,00 Mbit/s, mas isso é falta de medida, não um resultado.
- Em 24/11 não houve original, ROI 600/35 nem ROI 800/45.
