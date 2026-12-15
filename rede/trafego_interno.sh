#!/usr/bin/env bash
# Descobre O QUE é o tráfego interno do robô (NPC -> LPC) que enchia a fila do limitador do artigo:
# quais conexões, qual processo/nó ROS, quais tópicos, a que frequência e com que tamanho.
#
# No robô (NPC), sem precisar parar nada (só lê; não limita a rede):
#   cd /home/integration/ANYmalnew && sudo bash rede/trafego_interno.sh [IP_LPC] [segundos]
# Padrão: IP_LPC=192.168.0.168, 10 s de captura. Leva ~1-3 min. Robô ligado como na operação
# normal (de preferência o mesmo estado do experimento).
#
# Saída: rede/trafego_interno_<data>/  (resumo.md + arquivos brutos). Cole o resumo.md no chat.
set -u
LPC="${1:-192.168.0.168}"
DUR="${2:-10}"
IF="${IF:-$(ip -4 route get "$LPC" 2>/dev/null | sed -n 's/.* dev \([^ ]*\).*/\1/p')}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
SAIDA="$AQUI/trafego_interno_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$SAIDA"
[ "$(id -u)" = 0 ] || { echo "Rode com sudo (tcpdump e ss -p precisam)."; exit 1; }
command -v tcpdump >/dev/null || { echo "Falta o tcpdump."; exit 1; }
echo "Interface $IF, destino $LPC, $DUR s. Saída em $SAIDA"

# ---------- 1. captura: só cabeçalhos, nos dois sentidos ----------
echo "[1/4] capturando $DUR s..."
timeout "$DUR" tcpdump -i "$IF" -nn -tt -q -s 96 host "$LPC" 2>/dev/null > "$SAIDA/captura.txt"
ss -tunap > "$SAIDA/ss_tunap.txt" 2>&1
ss -tlnp > "$SAIDA/ss_escuta.txt" 2>&1

# ---------- 2. fluxos agrupados por (sentido, protocolo, porta do lado do NPC) ----------
echo "[2/4] agrupando fluxos..."
python3 - "$SAIDA" "$LPC" "$DUR" <<'PY'
import collections, re, sys, os, json
saida, lpc, dur = sys.argv[1], sys.argv[2], float(sys.argv[3])
rx = re.compile(r'^(\d+\.\d+) IP6? (\S+)\.(\d+) > (\S+)\.(\d+): (tcp|UDP|udp)[, ]*(?:length )?(\d+)?')
fl = collections.defaultdict(lambda: [0, 0, set()])
for l in open(os.path.join(saida, "captura.txt")):
    m = rx.match(l)
    if not m: continue
    _, sa, sp, da, dp, proto, n = m.groups()
    n = int(n or 0)
    if da == lpc:   chave = ("NPC->LPC", proto.upper(), int(sp)); outra = int(dp)
    else:           chave = ("LPC->NPC", proto.upper(), int(dp)); outra = int(sp)
    f = fl[chave]; f[0] += 1; f[1] += n; f[2].add(outra)
tot = sum(v[0] for v in fl.values()) or 1
linhas = []
for (sent, proto, porta), (pk, by, outras) in sorted(fl.items(), key=lambda kv: -kv[1][0]):
    linhas.append(dict(sentido=sent, proto=proto, porta_npc=porta, conexoes=len(outras),
                       pacotes_s=round(pk / dur, 1), carga_media_B=round(by / pk, 1) if pk else 0,
                       Mbit_s_com_cabecalho=round((by + 66 * pk) * 8 / dur / 1e6, 3),
                       pct_pacotes=round(100 * pk / tot, 1)))
json.dump(linhas, open(os.path.join(saida, "fluxos.json"), "w"), indent=1)
with open(os.path.join(saida, "fluxos.txt"), "w") as f:
    f.write(f"{'sentido':9} {'proto':5} {'porta NPC':>9} {'conex':>5} {'pac/s':>8} {'carga B':>8} {'Mbit/s':>7} {'%pac':>5}\n")
    for d in linhas[:25]:
        f.write(f"{d['sentido']:9} {d['proto']:5} {d['porta_npc']:>9} {d['conexoes']:>5} {d['pacotes_s']:>8} "
                f"{d['carga_media_B']:>8} {d['Mbit_s_com_cabecalho']:>7} {d['pct_pacotes']:>5}\n")
print(open(os.path.join(saida, "fluxos.txt")).read())
PY

# ---------- 3. porta -> processo -> nó ROS ----------
echo "[3/4] identificando processos e nós ROS..."
python3 - "$SAIDA" <<'PY' > "$SAIDA/processos.txt"
import json, os, re, sys
saida = sys.argv[1]
fl = json.load(open(os.path.join(saida, "fluxos.json")))
ss = open(os.path.join(saida, "ss_tunap.txt")).read().splitlines()
vistos = {}
for d in fl[:10]:
    porta = d["porta_npc"]
    pids = set()
    for l in ss:
        if re.search(r'[:\]]%d\s' % porta, l):
            pids.update(re.findall(r'pid=(\d+)', l))
    for pid in sorted(pids):
        try: cmd = open(f"/proc/{pid}/cmdline").read().replace("\0", " ").strip()
        except OSError: cmd = "?"
        no = re.search(r'__name:=(\S+)', cmd)
        print(f"porta {porta}\tpid {pid}\tno {('/' + no.group(1)) if no else '?'}\t{cmd[:300]}")
PY
cat "$SAIDA/processos.txt"

# ---------- 4. tópicos ROS desses nós para o LPC ----------
echo "[4/4] tópicos ROS..."
PID_ROS="$(awk -F'\t' '{print $2}' "$SAIDA/processos.txt" | sed 's/pid //' | head -1)"
if [ -n "$PID_ROS" ] && [ -r "/proc/$PID_ROS/environ" ]; then
    # usa exatamente o ambiente ROS do processo (ROS_MASTER_URI, caminhos, etc.)
    while IFS= read -r -d '' kv; do case "$kv" in ROS_*|PATH=*|LD_LIBRARY_PATH=*|PYTHONPATH=*|CMAKE_PREFIX_PATH=*|AMENT_*) export "$kv";; esac; done < "/proc/$PID_ROS/environ"
fi
env | grep '^ROS_' > "$SAIDA/ambiente_ros.txt"
DONO="$(stat -c %U "/proc/$PID_ROS" 2>/dev/null || echo integration)"
como() { sudo -E -u "$DONO" env PATH="$PATH" LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}" PYTHONPATH="${PYTHONPATH:-}" "$@"; }

if command -v rosnode >/dev/null; then
    echo "ROS 1 (master: ${ROS_MASTER_URI:-?})" | tee "$SAIDA/topicos.txt"
    for no in $(awk -F'\t' '{print $3}' "$SAIDA/processos.txt" | sed 's/no //' | grep -v '^?$' | sort -u); do
        como timeout 15 rosnode info "$no" > "$SAIDA/rosnode_$(echo "$no" | tr / _).txt" 2>&1
        # tópicos com conexão saindo para o LPC
        awk -v lpc="$LPC" '/^ \* topic:/{t=$3} /outbound/ && ($0 ~ lpc || $0 ~ /lpc/) && t!=""{print t}' \
            "$SAIDA/rosnode_$(echo "$no" | tr / _).txt" | sort -u > "$SAIDA/topicos_$(echo "$no" | tr / _).lst"
        echo "## nó $no -> LPC" | tee -a "$SAIDA/topicos.txt"
        while read -r t; do
            tipo="$(como timeout 5 rostopic type "$t" 2>/dev/null)"
            hz="$(como timeout 6 rostopic hz -w 200 "$t" 2>/dev/null | grep -m1 'average rate' | awk '{print $3}')"
            bw="$(como timeout 6 rostopic bw -w 200 "$t" 2>/dev/null | grep -m1 'average' | sed 's/average: //')"
            printf '%s\t%s\t%s Hz\t%s\n' "$t" "$tipo" "${hz:-?}" "${bw:-?}" | tee -a "$SAIDA/topicos.txt"
        done < "$SAIDA/topicos_$(echo "$no" | tr / _).lst"
    done
elif command -v ros2 >/dev/null; then
    echo "ROS 2 detectado: listando nós e tópicos (o mapeamento por porta é por participante DDS)" | tee "$SAIDA/topicos.txt"
    como timeout 20 ros2 node list >> "$SAIDA/topicos.txt" 2>&1
    como timeout 20 ros2 topic list -t >> "$SAIDA/topicos.txt" 2>&1
else
    echo "Não achei rosnode nem ros2 no ambiente do processo; veja processos.txt" | tee "$SAIDA/topicos.txt"
fi

# ---------- resumo ----------
{
  echo "# Tráfego interno NPC -> LPC ($(hostname), $(date '+%Y-%m-%d %H:%M'))"
  echo; echo "Interface $IF, captura de $DUR s, host $LPC."
  echo; echo '## Fluxos (por porta do NPC)'; echo '```'; cat "$SAIDA/fluxos.txt"; echo '```'
  echo; echo '## Processos'; echo '```'; cut -c1-220 "$SAIDA/processos.txt"; echo '```'
  echo; echo '## Tópicos (tópico, tipo, frequência, banda)'; echo '```'; cat "$SAIDA/topicos.txt"; echo '```'
} > "$SAIDA/resumo.md"
chown -R "${SUDO_USER:-root}" "$SAIDA" 2>/dev/null
echo; echo "Pronto: $SAIDA/resumo.md"
