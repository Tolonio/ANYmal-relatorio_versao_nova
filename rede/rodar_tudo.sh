#!/usr/bin/env bash
# Roda TUDO sozinho, a partir do notebook do laboratório (Linux), sem ninguém olhando:
#   1. diagnóstico de rede no robô (sem limite / artigo / destino ...)   ~6 min
#   2. liga o limitador novo (só para o IP do notebook)
#   3. experimento das condições que faltam (padrão: roi:600/35 roi:800/45, 3 repetições)
#   4. desliga o limitador (sempre, mesmo com erro ou Ctrl+C)
#   5. junta tudo em resultados/<data>/ e sobe para o GitHub
#
# Uso (na pasta do repositório, no notebook):
#   bash rede/rodar_tudo.sh
# Pede a senha do robô UMA vez no começo; depois pode sair de perto.
#
# Variáveis opcionais:
#   ROBO=192.168.0.169  USUARIO=integration  PASTA_ROBO=/home/integration/ANYmalnew
#   MISSAO=/home/integration/.ros/reports/2026-05-20
#   CONDICOES="roi:600/35 roi:800/45"  REPETICOES=3  PULAR_DIAG=1
set -u
cd "$(dirname "$0")/.."
REPO="$PWD"

ROBO="${ROBO:-192.168.0.169}"
USUARIO="${USUARIO:-integration}"
PASTA_ROBO="${PASTA_ROBO:-/home/integration/ANYmalnew}"
MISSAO="${MISSAO:-/home/integration/.ros/reports/2026-05-20}"
CONDICOES="${CONDICOES:-roi:600/35 roi:800/45}"
REPETICOES="${REPETICOES:-3}"
DATA="$(date +%Y-%m-%d_%H%M)"
DEST="$REPO/resultados/$DATA"
mkdir -p "$DEST"
LOG="$DEST/log.txt"

# IP do notebook na mesma rede do robô (rota até ele)
MEU_IP="$(ip -4 route get "$ROBO" 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p')"
if [ -z "$MEU_IP" ]; then echo "Não achei rota até $ROBO. O cabo está ligado?"; exit 1; fi

read -rsp "Senha do $USUARIO@$ROBO (usada no ssh e no sudo): " SENHA; echo

# Uma conexão ssh só, reaproveitada por todos os comandos (senha digitada uma vez)
CTL="/tmp/anymal-ssh-$$"
SSH=(ssh -o ControlPath="$CTL" -o StrictHostKeyChecking=accept-new "$USUARIO@$ROBO")
if command -v sshpass >/dev/null; then
    SSHPASS="$SENHA" sshpass -e ssh -fN -o ControlMaster=yes -o ControlPath="$CTL" \
        -o ControlPersist=4h -o StrictHostKeyChecking=accept-new "$USUARIO@$ROBO" || exit 1
else
    echo "(sshpass não instalado: o ssh vai pedir a senha mais uma vez)"
    ssh -fN -o ControlMaster=yes -o ControlPath="$CTL" -o ControlPersist=4h \
        -o StrictHostKeyChecking=accept-new "$USUARIO@$ROBO" || exit 1
fi
robo_sudo() { printf '%s\n' "$SENHA" | "${SSH[@]}" "cd $PASTA_ROBO && sudo -S -p '' $*"; }

IPERF_PID=""
final() {
    echo; echo "== desligando o limitador =="
    robo_sudo bash rede/limitar.sh desligar >>"$LOG" 2>&1 || echo "ATENÇÃO: não consegui desligar o limitador!"
    robo_sudo bash rede/limitar.sh status >>"$LOG" 2>&1
    [ -n "$IPERF_PID" ] && kill "$IPERF_PID" 2>/dev/null
    ssh -o ControlPath="$CTL" -O exit "$USUARIO@$ROBO" 2>/dev/null
}
trap final EXIT
trap 'exit 130' INT TERM

exec > >(tee -a "$LOG") 2>&1
echo "== $(date) | notebook $MEU_IP -> robô $ROBO =="
"${SSH[@]}" "hostname; cd $PASTA_ROBO && git pull --ff-only && git log -1 --oneline; ss -ltn | grep 5051 || echo 'SERVIDOR NÃO ESTÁ NA 5051'"

# ---------- 1. diagnóstico ----------
if [ "${PULAR_DIAG:-0}" != 1 ]; then
    echo; echo "== 1/3 diagnóstico de rede (~6 min) =="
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

# ---------- 2. limitador novo ----------
echo; echo "== 2/3 limitador: 3 Mbit/s + 167 ms só para $MEU_IP =="
robo_sudo bash rede/limitar.sh destino "$MEU_IP"
robo_sudo bash rede/limitar.sh status | head -20

# ---------- 3. experimento ----------
echo; echo "== 3/3 experimento: $CONDICOES x $REPETICOES =="
# shellcheck disable=SC2086
python3 experimento_pc.py --robo "http://$ROBO:5051" --missao "$MISSAO" \
    --condicoes $CONDICOES --repeticoes "$REPETICOES" --saida "$DEST/experimento"

# ---------- junta e sobe ----------
# o experimento anterior (169 fotos, 3 repetições), se existir aqui, vai junto para os gráficos
for antigo in exp_2026-05-20 "$HOME/ANYmal-relatorio_versao_nova/exp_2026-05-20"; do
    if [ -f "$antigo/medicoes.csv" ] && [ ! -d "$REPO/resultados/exp_2026-05-20" ]; then
        mkdir -p "$REPO/resultados/exp_2026-05-20"
        cp "$antigo"/*.csv "$REPO/resultados/exp_2026-05-20/" 2>/dev/null; break
    fi
done
find "$REPO/resultados" -name '*.zip' -delete
echo; echo "== enviando resultados para o GitHub =="
git add resultados && git commit -qm "Resultados $DATA (diagnóstico + $CONDICOES)" \
  && { git pull -q --rebase && git push -q && echo "ENVIADO: resultados/$DATA"; } \
  || echo "Não consegui enviar ao GitHub; os arquivos estão em $DEST"
