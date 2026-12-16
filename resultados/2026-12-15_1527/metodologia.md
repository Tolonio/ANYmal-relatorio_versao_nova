# Como a rede foi limitada nesta rodada (2026-12-15_1527)

- Robô: 192.168.0.169 (computador de navegação do ANYmal d021), interface `enp0s31f6`
- Estação de operação (notebook): 192.168.0.5
- Inspeção: `/home/integration/.ros/reports/2026-05-20`
- Condições: original 600/35 800/45 1200/70 1600/85 roi:600/35 roi:800/45 roi:1200/70 roi:1600/85
- Repetições: 3 com o limitador, 3 sem limite; ordem sorteada
  dentro de cada repetição (semente 2026), 10 s de pausa entre execuções;
  uma execução por vez (nenhum download disputa o link com outro).

## Limitador usado no bloco "destino" (`rede/limitar.sh destino 192.168.0.5`)

Emula o enlace da planta (3 Mbit/s, 167 ms) só para o tráfego que sai do robô para a
estação de operação. O tráfego interno do robô (ROS, sensores, NPC <-> LPC) fica fora do
limite, porque na planta ele não atravessa o enlace externo.

```
tc qdisc add dev enp0s31f6 root handle 1: htb default 20
tc class add dev enp0s31f6 parent 1: classid 1:10 htb rate 3mbit ceil 3mbit burst 15k cburst 15k
tc class add dev enp0s31f6 parent 1: classid 1:20 htb rate 1gbit ceil 1gbit quantum 60000
tc qdisc add dev enp0s31f6 parent 1:10 handle 10: netem delay 167ms limit 140
tc qdisc add dev enp0s31f6 parent 1:20 handle 20: fq_codel
tc filter add dev enp0s31f6 parent 1: protocol ip prio 1 u32 match ip dst 192.168.0.5/32 flowid 1:10
```

## Por que não o limitador antigo (o do artigo)

O antigo punha `tbf rate 3mbit` + `netem delay 167ms limit 140` na raiz da interface,
limitando também o tráfego interno do robô (~4.300 pacotes/s pequenos do NPC .169 para
o LPC .168 no diagnóstico de 24/11/2026). A fila de 140 pacotes ficava cheia desse
tráfego e descartava os pacotes do relatório: 0,08 Mbit/s em vez de ~2,8 Mbit/s.
Ver `diagnostico_*/` e `diagnostico_analise.txt` desta rodada.

## Provas desta rodada

- `tc/<bloco>_antes.txt` e `tc/<bloco>_depois.txt`: o que estava aplicado, com contadores
  (bytes enviados e descartes por fila)
- `tc/ping_<bloco>.txt`: RTT notebook <-> robô em cada bloco
- `<bloco>/coletor/`: CSV 1 Hz do robô durante cada execução (tx, ping, descartes)
