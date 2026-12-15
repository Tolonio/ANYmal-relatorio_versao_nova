#!/usr/bin/env bash
# Roda TODOS os experimentos sozinho, a partir do notebook do laboratório (Linux).
#
#   bash rede/rodar_tudo.sh
#
# Pede a senha do robô UMA vez no começo; depois pode sair de perto (~2 h com o padrão).
# O notebook não entra em suspensão enquanto roda.
#
# O que faz, em ordem:
#   0. confere tudo antes de começar (rota, robô, servidor 5051, inspeção, disco)
#   1. diagnóstico de rede (iperf3: sem limite, limitador do artigo, limitador novo...)  ~6 min
#   2. bloco "destino": limitador novo (3 Mbit/s + 167 ms só para o notebook),
#      TODAS as condições x 3 repetições  <- o resultado principal do artigo
#   3. bloco "sem_limite": sem tc, TODAS as condições x 3 repetições
#      (mostra o tempo de processamento puro e o ganho que vem só da compressão)
#   4. (opcional, INCLUIR_ARTIGO=1) bloco "artigo": limitador antigo, 600/35 x 1,
#      para documentar a queda de vazão com uma transferência real
#   5. desliga o limitador (sempre, mesmo com erro ou Ctrl+C)
#   6. grava a configuração do tc e o ping de cada bloco (prova do que foi aplicado),
#      escreve metodologia.md e resumo_geral.md e sobe tudo para o GitHub
#
# Variáveis opcionais (ex.: REPETICOES=5 bash rede/rodar_tudo.sh):
#   ROBO=192.168.0.169  USUARIO=integration  PASTA_ROBO=/home/integration/ANYmalnew
#   MISSAO=/home/integration/.ros/reports/2026-05-20
#   CONDICOES="original 600/35 800/45 1200/70 1600/85 roi:600/35 roi:800/45 roi:1200/70 roi:1600/85"
#   REPETICOES=3   REP_SEM_LIMITE=3   SEMENTE=2026
#   BLOCOS="destino sem_limite"     PULAR_DIAG=1     INCLUIR_ARTIGO=1
#
# ATENÇÃO: o diagnóstico e o bloco "artigo" limitam também a rede INTERNA do robô por alguns
# segundos/minutos. Deixe o robô deitado/parado, nunca andando.
set -u

# não deixar o notebook dormir no meio
if [ -z "${_INIBIDO:-}" ] && command -v systemd-inhibit >/dev/null \
   && systemd-inhibit --what=sleep:idle --why=teste true 2>/dev/null; then
    export _INIBIDO=1
    exec systemd-inhibit --what=sleep:idle --who="ANYmal" --why="experimento ANYmal" bash "$0" "$@"
fi

cd "$(dirname "$0")/.." || exit 1
REPO="$PWD"

ROBO="${ROBO:-192.168.0.169}"
USUARIO="${USUARIO:-integration}"
PASTA_ROBO="${PASTA_ROBO:-/home/integration/ANYmalnew}"
MISSAO="${MISSAO:-/home/integration/.ros/reports/2026-05-20}"
CONDICOES="${CONDICOES:-original 600/35 800/45 1200/70 1600/85 roi:600/35 roi:800/45 roi:1200/70 roi:1600/85}"
REPETICOES="${REPETICOES:-3}"
REP_SEM_LIMITE="${REP_SEM_LIMITE:-3}"
SEMENTE="${SEMENTE:-2026}"
BLOCOS="${BLOCOS:-destino sem_limite}"
[ "${INCLUIR_ARTIGO:-0}" = 1 ] && BLOCOS="$BLOCOS artigo"
CONDICOES_ARTIGO="${CONDICOES_ARTIGO:-600/35}"
REP_ARTIGO="${REP_ARTIGO:-1}"
IF_ROBO="${IF_ROBO:-enp0s31f6}"
DATA="$(date +%Y-%m-%d_%H%M)"
DEST="$REPO/resultados/$DATA"
mkdir -p "$DEST/tc"
LOG="$DEST/log.txt"

# ---------- 0. conferências locais ----------
MEU_IP="$(ip -4 route get "$ROBO" 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p')"
if [ -z "$MEU_IP" ]; then echo "Não achei rota até $ROBO. O cabo está ligado?"; exit 1; fi
command -v python3 >/dev/null || { echo "Falta o python3 no notebook."; exit 1; }
TEM_IPERF=1
command -v iperf3 >/dev/null || { TEM_IPERF=0; echo "(iperf3 não instalado no notebook: vou pular o diagnóstico."
                                  echo " Para incluir: sudo apt install iperf3)"; }

read -rsp "Senha do $USUARIO@$ROBO (usada no ssh e no sudo): " SENHA; echo

# Uma conexão ssh só, reaproveitada por todos os comandos (senha digitada uma vez)
CTL="/tmp/anymal-ssh-$$"
SSH=(ssh -o ControlPath="$CTL" -o StrictHostKeyChecking=accept-new "$USUARIO@$ROBO")
if command -v sshpass >/dev/null; then
    SSHPASS="$SENHA" sshpass -e ssh -fN -o ControlMaster=yes -o ControlPath="$CTL" \
        -o ControlPersist=10h -o ServerAliveInterval=30 -o StrictHostKeyChecking=accept-new \
        "$USUARIO@$ROBO" || { echo "Senha errada ou robô inacessível."; exit 1; }
else
    echo "(sshpass não instalado: o ssh vai pedir a senha mais uma vez)"
    ssh -fN -o ControlMaster=yes -o ControlPath="$CTL" -o ControlPersist=10h \
        -o ServerAliveInterval=30 -o StrictHostKeyChecking=accept-new "$USUARIO@$ROBO" || exit 1
fi
robo_sudo() { printf '%s\n' "$SENHA" | "${SSH[@]}" "cd $PASTA_ROBO && sudo -S -p '' $*"; }
robo_sudo true || { echo "O sudo no robô recusou a senha."; exit 1; }

IPERF_PID=""
final() {
    echo; echo "== desligando o limitador =="
    robo_sudo bash rede/limitar.sh desligar >>"$LOG" 2>&1 || echo "ATENÇÃO: não consegui desligar o limitador! Rode no robô: sudo tc qdisc del dev $IF_ROBO root"
    robo_sudo bash rede/limitar.sh status >>"$LOG" 2>&1
    [ -n "$IPERF_PID" ] && kill "$IPERF_PID" 2>/dev/null
    ssh -o ControlPath="$CTL" -O exit "$USUARIO@$ROBO" 2>/dev/null
}
trap final EXIT
trap 'exit 130' INT TERM

export PYTHONUNBUFFERED=1   # sem isso o python guarda a saída (vai por pipe para o tee) e a tela parece travada
exec > >(tee -a "$LOG") 2>&1
echo "== $(date) | notebook $MEU_IP -> robô $ROBO =="
echo "blocos: $BLOCOS | condições: $CONDICOES | repetições: $REPETICOES (sem limite: $REP_SEM_LIMITE)"

# ---------- 0. conferências no robô ----------
"${SSH[@]}" "hostname; cd $PASTA_ROBO && (git pull --ff-only || echo '(git pull no robô falhou; uso a versão que está lá)'); git log -1 --oneline"
if ! "${SSH[@]}" "ss -ltn | grep -q ':5051 '"; then
    echo "O servidor não está rodando na porta 5051 do robô. Inicie com: cd $PASTA_ROBO && bash iniciar.sh"; exit 1
fi
if ! "${SSH[@]}" "test -d '$MISSAO'"; then echo "Não achei a inspeção $MISSAO no robô."; exit 1; fi
"${SSH[@]}" "echo -n 'fotos na inspeção: '; find '$MISSAO' -iname '*.jpg' -o -iname '*.png' | wc -l; df -h $PASTA_ROBO | tail -1" \
    | tee "$DEST/robo_inspecao.txt"
LIVRE_KB="$("${SSH[@]}" "df -Pk $PASTA_ROBO | tail -1 | awk '{print \$4}'")"
if [ "${LIVRE_KB:-0}" -lt 2000000 ]; then echo "ATENÇÃO: menos de 2 GB livres no robô (${LIVRE_KB} kB)."; fi

# ---------- ajudantes ----------
TC_SHOW="PATH=\$PATH:/sbin:/usr/sbin; tc -s qdisc show dev $IF_ROBO; echo; tc -s class show dev $IF_ROBO; echo; tc filter show dev $IF_ROBO"
registrar_tc() {   # registrar_tc <nome>: guarda exatamente o que está aplicado na interface do robô
    { echo "# $(date -Iseconds)  robô $ROBO  interface $IF_ROBO  ($1)"; "${SSH[@]}" "$TC_SHOW"; } > "$DEST/tc/$1.txt" 2>&1
}
medir_ping() {     # medir_ping <nome>: RTT notebook <-> robô (com o limitador deve dar ~167 ms + base)
    ping -c 20 -i 0.5 "$ROBO" > "$DEST/tc/ping_$1.txt" 2>&1
    echo "   ping ($1): $(tail -1 "$DEST/tc/ping_$1.txt")"
}
rodar_bloco() {    # rodar_bloco <nome> <repetições> <condições...>
    local nome="$1" reps="$2"; shift 2
    echo; echo "== bloco $nome: $* x $reps ($(date +%H:%M)) =="
    registrar_tc "${nome}_antes"; medir_ping "$nome"
    # shellcheck disable=SC2068
    python3 experimento_pc.py --robo "http://$ROBO:5051" --missao "$MISSAO" \
        --condicoes $@ --repeticoes "$reps" --semente "$SEMENTE" \
        --rotulo "$nome ($DATA)" --saida "$DEST/$nome" \
        || echo "   (bloco $nome terminou com alguma execução com erro; veja $nome/medicoes.csv)"
    registrar_tc "${nome}_depois"
    git -C "$REPO" add "resultados/$DATA" >/dev/null 2>&1 && \
        git -C "$REPO" commit -qm "Resultados $DATA: bloco $nome" >/dev/null 2>&1
}

# ---------- 1. diagnóstico ----------
if [ "${PULAR_DIAG:-0}" != 1 ] && [ "$TEM_IPERF" = 1 ]; then
    echo; echo "== diagnóstico de rede (~6 min) =="
    iperf3 -s >/dev/null 2>&1 & IPERF_PID=$!
    sleep 1
    robo_sudo bash rede/diagnostico_rede.sh "$MEU_IP"
    kill "$IPERF_PID" 2>/dev/null; IPERF_PID=""
    ULT="$("${SSH[@]}" "ls -dt $PASTA_ROBO/rede/diagnostico_* 2>/dev/null | head -1")"
    if [ -n "$ULT" ]; then
        scp -q -r -o ControlPath="$CTL" "$USUARIO@$ROBO:$ULT" "$DEST/" && echo "diagnóstico copiado: $(basename "$ULT")"
        python3 rede/analisar_diagnostico.py "$DEST/$(basename "$ULT")" > "$DEST/diagnostico_analise.txt" 2>&1 \
            && cat "$DEST/diagnostico_analise.txt"
    fi
fi

# ---------- 2..4. blocos ----------
for bloco in $BLOCOS; do
    case "$bloco" in
      destino)
        robo_sudo bash rede/limitar.sh destino "$MEU_IP" >/dev/null
        # shellcheck disable=SC2086
        rodar_bloco destino "$REPETICOES" $CONDICOES ;;
      sem_limite)
        robo_sudo bash rede/limitar.sh desligar >/dev/null
        # shellcheck disable=SC2086
        rodar_bloco sem_limite "$REP_SEM_LIMITE" $CONDICOES ;;
      artigo)
        robo_sudo bash rede/limitar.sh artigo >/dev/null
        # shellcheck disable=SC2086
        rodar_bloco artigo "$REP_ARTIGO" $CONDICOES_ARTIGO ;;
      *) echo "bloco desconhecido: $bloco (use destino, sem_limite, artigo)" ;;
    esac
    robo_sudo bash rede/limitar.sh desligar >/dev/null
done

# ---------- metodologia (o que foi aplicado, para o artigo) ----------
cat > "$DEST/metodologia.md" <<EOF
# Como a rede foi limitada nesta rodada ($DATA)

- Robô: $ROBO (computador de navegação do ANYmal d021), interface \`$IF_ROBO\`
- Estação de operação (notebook): $MEU_IP
- Inspeção: \`$MISSAO\`
- Condições: $CONDICOES
- Repetições: $REPETICOES com o limitador, $REP_SEM_LIMITE sem limite; ordem sorteada
  dentro de cada repetição (semente $SEMENTE), 10 s de pausa entre execuções;
  uma execução por vez (nenhum download disputa o link com outro).

## Limitador usado no bloco "destino" (\`rede/limitar.sh destino $MEU_IP\`)

Emula o enlace da planta (3 Mbit/s, 167 ms) só para o tráfego que sai do robô para a
estação de operação. O tráfego interno do robô (ROS, sensores, NPC <-> LPC) fica fora do
limite, porque na planta ele não atravessa o enlace externo.

\`\`\`
tc qdisc add dev $IF_ROBO root handle 1: htb default 20
tc class add dev $IF_ROBO parent 1: classid 1:10 htb rate 3mbit ceil 3mbit burst 15k cburst 15k
tc class add dev $IF_ROBO parent 1: classid 1:20 htb rate 1gbit ceil 1gbit quantum 60000
tc qdisc add dev $IF_ROBO parent 1:10 handle 10: netem delay 167ms limit 140
tc qdisc add dev $IF_ROBO parent 1:20 handle 20: fq_codel
tc filter add dev $IF_ROBO parent 1: protocol ip prio 1 u32 match ip dst $MEU_IP/32 flowid 1:10
\`\`\`

## Por que não o limitador antigo (o do artigo)

O antigo punha \`tbf rate 3mbit\` + \`netem delay 167ms limit 140\` na raiz da interface,
limitando também o tráfego interno do robô (~4.300 pacotes/s pequenos do NPC .169 para
o LPC .168 no diagnóstico de 24/11/2026). A fila de 140 pacotes ficava cheia desse
tráfego e descartava os pacotes do relatório: 0,08 Mbit/s em vez de ~2,8 Mbit/s.
Ver \`diagnostico_*/\` e \`diagnostico_analise.txt\` desta rodada.

## Provas desta rodada

- \`tc/<bloco>_antes.txt\` e \`tc/<bloco>_depois.txt\`: o que estava aplicado, com contadores
  (bytes enviados e descartes por fila)
- \`tc/ping_<bloco>.txt\`: RTT notebook <-> robô em cada bloco
- \`<bloco>/coletor/\`: CSV 1 Hz do robô durante cada execução (tx, ping, descartes)
EOF

# ---------- junta e sobe ----------
for antigo in exp_2026-05-20 "$HOME/ANYmal-relatorio_versao_nova/exp_2026-05-20"; do
    if [ -f "$antigo/medicoes.csv" ] && [ ! -d "$REPO/resultados/exp_2026-05-20" ]; then
        mkdir -p "$REPO/resultados/exp_2026-05-20"
        cp "$antigo"/*.csv "$REPO/resultados/exp_2026-05-20/" 2>/dev/null; break
    fi
done
python3 rede/juntar_resultados.py "$DEST" && cat "$DEST/resumo_geral.md"
find "$REPO/resultados" -name '*.zip' -delete
echo; echo "== enviando resultados para o GitHub =="
git add resultados && git commit -qm "Resultados $DATA (diagnóstico + blocos: $BLOCOS)" >/dev/null 2>&1
{ git pull -q --rebase && git push -q && echo "ENVIADO: resultados/$DATA"; } \
  || echo "Não consegui enviar ao GitHub; os arquivos estão em $DEST"
echo "== fim: $(date) =="
