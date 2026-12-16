# Diagnóstico de rede: diagnostico_20261215_192646

- kernel: 6.8.0-47-lowlatency
- pc: 192.168.0.5
- interface: enp0s31f6
- controle de congestionamento: cubic

## Tráfego de fundo (15 s sem download)

| Situação | Saindo da interface | Pacotes/s | Perda de ping | RTT médio | Descartes na fila | Fila ocupada no fim |
|---|---|---|---|---|---|---|
| sem limite | 0.00 Mbit/s | 2 | 0% | 0 ms | 0 | 0/10240 pacotes |
| limite do artigo | 0.00 Mbit/s | 2 | 0% | 168 ms | 0 | 0/140 pacotes |

Para onde vai o tráfego de fundo (sem limite; Mbit/s só da carga útil, sem cabeçalhos):

- 192.168.0.5: 1 pacotes/s (58%), 0.00 Mbit/s, 64 B por pacote  ← PC
- 192.168.0.168: 0 pacotes/s (29%), 0.00 Mbit/s, 48 B por pacote
- 191.238.212.27: 0 pacotes/s (12%), 0.00 Mbit/s, 148 B por pacote

## Envio TCP robô → PC (iperf3)

| Configuração | Vazão | Retransmissões | Perda de ping | RTT médio | Descartes na fila | cwnd (mediana) |
|---|---|---|---|---|---|---|
| sem limite (referência) | 94.131 Mbit/s | 254 | 0% | 4 ms | 0 | 20 |
| artigo: tbf + netem limit 140 | 2.809 Mbit/s | 0 | 0% | 680 ms | 4 | 10 |
| só tbf 3 Mbit/s | 2.848 Mbit/s | 0 | 0% | 151 ms | 0 | 22 |
| só netem 167 ms | 24.019 Mbit/s | 62 | 0% | 168 ms | 0 | 15 |
| artigo com fila 1000 | 2.814 Mbit/s | 0 | 0% | 1729 ms | 0 | 10 |
| artigo sem TSO/GSO | the server is busy running a test. try again later | — | 0% | 168 ms | 0 | — |
| 3 Mbit/s + 167 ms só para o PC | 2.809 Mbit/s | 0 | 0% | 784 ms | 3 | 10 |

## Leitura automática

- Só a taxa (tbf) entrega 2.85 Mbit/s: o limite de 3 Mbit/s sozinho não explica a queda.
- Só o atraso entrega 24.02 Mbit/s: 167 ms sozinho não explica a queda.
- Aumentar a fila do netem para 1000: 2.81 Mbit/s (artigo: 2.81).
- Desligar TSO/GSO: 0.00 Mbit/s (artigo: 2.81).
- Limitar só o tráfego para o PC: 2.81 Mbit/s (artigo: 2.81).
- Com o limite só para o PC o envio chega perto de 3 Mbit/s: a emulação do artigo limitava também o tráfego interno do robô. Use 'rede/limitar.sh destino <IP_DO_PC>' nas próximas medições.
