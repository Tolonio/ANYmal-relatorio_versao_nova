"""Gera todas as figuras e tabelas consolidadas dos experimentos do ANYmal d021.

Lê tudo o que está em ../resultados (as duas rodadas: 24/11/2026 e 15/12/2026),
junta numa tabela só e salva em analise/figuras/ (PNG + PDF) e analise/dados/.

Uso:  python analise/plotar_tudo.py
"""
import csv
import glob
import json
import os
import re
import statistics as st
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(AQUI, "..", "resultados")
FIG = os.path.join(AQUI, "figuras")
DAD = os.path.join(AQUI, "dados")
os.makedirs(FIG, exist_ok=True)
os.makedirs(DAD, exist_ok=True)

# Paleta (validada para daltonismo): azul = uniforme, laranja = ROI
AZUL, LARANJA, VERDE_AGUA, AMARELO, VIOLETA = "#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2"
TINTA, TINTA2, GRADE = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": TINTA2, "axes.labelcolor": TINTA,
    "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.titlesize": 10,
    "axes.titleweight": "bold", "pdf.fonttype": 42, "figure.dpi": 100,
})

RES_ORDEM = ["600/35", "800/45", "1200/70", "1600/85"]
CONDS = ["original"] + [p + c for c in RES_ORDEM for p in ("", "roi:")]
BLOCOS = {
    "1512_destino": ("2026-12-15_1527/destino", "15/12 · 3 Mbit/s + 167 ms"),
    "1512_sem_limite": ("2026-12-15_1527/sem_limite", "15/12 · sem limite (LAN)"),
    "2411_destino": ("2026-11-24_exp_2026-05-20", "24/11 · 3 Mbit/s + 167 ms"),
}


def rotulo(c):
    return "ROI " + c[4:] if c.startswith("roi:") else c


def cor(c):
    return TINTA2 if c == "original" else (LARANJA if c.startswith("roi:") else AZUL)


def estilo(ax, eixo="y"):
    ax.grid(axis=eixo, color=GRADE, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, nome + ".png"), dpi=170)
    fig.savefig(os.path.join(FIG, nome + ".pdf"))
    plt.close(fig)
    print("  figura:", nome)


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- carregar
def carregar_medicoes():
    linhas = []
    for bloco, (pasta, _) in BLOCOS.items():
        for r in csv.DictReader(open(os.path.join(RES, pasta, "medicoes.csv"), encoding="utf-8")):
            r = dict(r)
            r["bloco"] = bloco
            linhas.append(r)
    return linhas


def carregar_coletor(bloco, job_csv):
    pasta = BLOCOS[bloco][0]
    p = os.path.join(RES, pasta, "coletor", job_csv)
    if not job_csv or not os.path.exists(p):
        return []
    return [r for r in csv.DictReader(open(p, encoding="utf-8")) if r.get("fase") != "fase"]


med = carregar_medicoes()
ok = [r for r in med if r["status"] == "ok"]
print(f"{len(med)} execuções lidas ({len(ok)} ok)")


def grupo(bloco, cond, chave):
    return [f(r[chave]) for r in ok if r["bloco"] == bloco and r["condicao"] == cond and f(r[chave]) is not None]


def media(bloco, cond, chave):
    v = grupo(bloco, cond, chave)
    return st.mean(v) if v else None


def dp(bloco, cond, chave):
    v = grupo(bloco, cond, chave)
    return st.stdev(v) if len(v) > 1 else 0.0


# ---------------------------------------------------------------- tabela consolidada
CHAVES = ["tamanho_bytes", "t_processamento_s", "t_traducao_s", "t_compressao_s", "t_pdf_s", "t_zip_s",
          "t_transferencia_s", "t_total_s", "taxa_Mbps", "coletor_perda_ping_pct", "coletor_descartes_qdisc"]
orig_mb = media("1512_destino", "original", "tamanho_bytes") / 1048576
with open(os.path.join(DAD, "todas_execucoes.csv"), "w", newline="", encoding="utf-8") as fo:
    campos = ["bloco"] + [k for k in med[0].keys() if k != "bloco"]
    w = csv.DictWriter(fo, fieldnames=campos)
    w.writeheader()
    w.writerows(med)
with open(os.path.join(DAD, "resumo_consolidado.csv"), "w", newline="", encoding="utf-8") as fo:
    w = csv.writer(fo)
    w.writerow(["bloco", "condicao", "n", "tamanho_MB", "pct_original"] +
               [k + s for k in CHAVES[1:] for s in ("_media", "_dp")])
    for b in BLOCOS:
        for c in CONDS:
            n = len(grupo(b, c, "t_total_s"))
            if not n:
                continue
            mb = media(b, c, "tamanho_bytes") / 1048576
            w.writerow([b, c, n, round(mb, 3), round(100 * mb / orig_mb, 2)] +
                       [round(x, 4) if x is not None else "" for k in CHAVES[1:] for x in (media(b, c, k), dp(b, c, k))])
print("  dados: todas_execucoes.csv, resumo_consolidado.csv")

# ---------------------------------------------------------------- 01 tamanho
fig, ax = plt.subplots(figsize=(7.2, 3.6))
xs = list(range(len(CONDS)))
mbs = [media("1512_destino", c, "tamanho_bytes") / 1048576 for c in CONDS]
ax.bar(xs, mbs, color=[cor(c) for c in CONDS], width=0.7, edgecolor="white", linewidth=2)
for x, v in zip(xs, mbs):
    ax.text(x, v * 1.12, f"{v:.1f} MB\n{100 * v / orig_mb:.1f}%", ha="center", fontsize=7, color=TINTA)
ax.set_yscale("log")
ax.set_ylim(2, 3000)
ax.set_xticks(xs, [rotulo(c) for c in CONDS], rotation=30, ha="right", rotation_mode="anchor")
ax.set_ylabel("Tamanho do pacote (MB, log)")
ax.set_title("Tamanho do relatório por condição (inspeção 2026-05-20, 169 fotos)")
ax.legend(handles=[Patch(color=TINTA2, label="Original"), Patch(color=AZUL, label="Uniforme"),
                   Patch(color=LARANJA, label="ROI")], frameon=False, ncol=3, loc="upper right")
estilo(ax)
salvar(fig, "01_tamanho_pacote")

# ---------------------------------------------------------------- 02 ganho ROI vs uniforme
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.2))
ganho_tam = [100 * (1 - media("1512_destino", "roi:" + r, "tamanho_bytes") / media("1512_destino", r, "tamanho_bytes")) for r in RES_ORDEM]
ganho_tot = [100 * (1 - media("1512_destino", "roi:" + r, "t_total_s") / media("1512_destino", r, "t_total_s")) for r in RES_ORDEM]
for ax, g, tit in [(axs[0], ganho_tam, "Redução de tamanho"), (axs[1], ganho_tot, "Redução do tempo total (3 Mbit/s)")]:
    ax.bar(RES_ORDEM, g, color=LARANJA, width=0.6)
    for i, v in enumerate(g):
        ax.text(i, v + 0.6 if v >= 0 else 0.6, f"{v:.1f}%", ha="center", fontsize=8)
    ax.axhline(0, color=TINTA2, linewidth=0.8)
    ax.set_title(tit)
    ax.set_ylabel("ROI vs. uniforme (%)")
    ax.set_xlabel("Resolução / qualidade JPEG")
    estilo(ax)
salvar(fig, "02_ganho_roi")

# ---------------------------------------------------------------- 03 tempo empilhado, dois blocos
fig, axs = plt.subplots(1, 2, figsize=(8.5, 3.8))
C3 = CONDS[1:]  # o original (36,9 min com limite) esmagaria a escala linear; ele aparece no painel 00
for ax, b in zip(axs, ["1512_destino", "1512_sem_limite"]):
    y = list(range(len(C3)))[::-1]
    p = [media(b, c, "t_processamento_s") for c in C3]
    t = [media(b, c, "t_transferencia_s") for c in C3]
    ax.barh(y, p, height=0.65, color=VIOLETA, edgecolor="white", linewidth=1.5)
    ax.barh(y, t, left=p, height=0.65, color=VERDE_AGUA, edgecolor="white", linewidth=1.5)
    for yi, pi, ti in zip(y, p, t):
        ax.text(pi + ti + 3, yi, f"{pi + ti:.0f} s", va="center", fontsize=7)
    ax.set_yticks(y, [rotulo(c) for c in C3])
    ax.set_xlabel("Processamento + transferência (s)")
    o = media(b, "original", "t_processamento_s") + media(b, "original", "t_transferencia_s")
    ax.set_title(BLOCOS[b][1] + f"\n(original: {o/60:.1f} min)" if o > 120 else BLOCOS[b][1] + f"\n(original: {o:.0f} s)", fontsize=9)
    estilo(ax, "x")
axs[0].set_xlim(0, 235)
axs[1].set_xlim(0, 60)
axs[1].legend(handles=[Patch(color=VIOLETA, label="Processamento no robô"), Patch(color=VERDE_AGUA, label="Transferência")],
              frameon=False, loc="lower right", fontsize=7)
salvar(fig, "03_tempo_entrega_com_e_sem_limite")

# ---------------------------------------------------------------- 04 etapas do processamento
fig, ax = plt.subplots(figsize=(7.2, 3.6))
etapas = [("t_traducao_s", "Tradução", AMARELO), ("t_compressao_s", "Compressão", AZUL),
          ("t_pdf_s", "PDF", VERDE_AGUA), ("t_zip_s", "ZIP", VIOLETA)]
base = [0.0] * len(CONDS)
for k, nome, c in etapas:
    v = [media("1512_destino", cd, k) or 0 for cd in CONDS]
    ax.bar(xs, v, bottom=base, color=c, width=0.7, edgecolor="white", linewidth=1.5, label=nome)
    base = [a + b for a, b in zip(base, v)]
for x, cd, tot in zip(xs, CONDS, base):
    ax.text(x, tot + 0.8, f"{media('1512_destino', cd, 't_processamento_s'):.1f} s", ha="center", fontsize=7)
ax.set_xticks(xs, [rotulo(c) for c in CONDS], rotation=30, ha="right", rotation_mode="anchor")
ax.set_ylabel("Tempo (s)")
ax.set_title("Onde o robô gasta o tempo de processamento (15/12, média de 3)")
ax.legend(frameon=False, ncol=4, loc="upper left", fontsize=8)
estilo(ax)
salvar(fig, "04_etapas_processamento")

# ---------------------------------------------------------------- 05 tamanho x tempo (log-log), modelo
fig, ax = plt.subplots(figsize=(6.4, 4.2))
for b, mk, nome in [("1512_destino", "o", "3 Mbit/s + 167 ms"), ("1512_sem_limite", "^", "sem limite")]:
    for c in CONDS:
        x = [v / 1048576 for v in grupo(b, c, "tamanho_bytes")]
        y = grupo(b, c, "t_total_s")
        ax.scatter(x, y, s=34, marker=mk, color=cor(c), edgecolor="white", linewidth=0.8, zorder=3)
xx = [3, 900]
for taxa, txt in [(2.82, "só transferência a 2,82 Mbit/s"), (94.0, "só transferência a 94 Mbit/s")]:
    ax.plot(xx, [s * 8.388608 / taxa for s in xx], "--", color=TINTA2, linewidth=0.8)
    ax.text(xx[1] * 0.75, xx[1] * 8.388608 / taxa * 0.45, txt, fontsize=7, color=TINTA2, ha="right", rotation_mode="anchor")
ax.set_xscale("log")
ax.set_yscale("log")
fmt = FuncFormatter(lambda v, _: f"{v:g}")
ax.xaxis.set_major_formatter(fmt)
ax.yaxis.set_major_formatter(fmt)
ax.set_xlabel("Tamanho do pacote (MB)")
ax.set_ylabel("Tempo total de entrega (s)")
ax.set_title("Tamanho × tempo: todas as 54 execuções de 15/12")
ax.legend(handles=[
    plt.Line2D([], [], marker="o", ls="", color=TINTA2, label="3 Mbit/s + 167 ms"),
    plt.Line2D([], [], marker="^", ls="", color=TINTA2, label="sem limite"),
    Patch(color=AZUL, label="Uniforme"), Patch(color=LARANJA, label="ROI")], frameon=False, fontsize=7, loc="upper left")
estilo(ax, "both")
salvar(fig, "05_tamanho_vs_tempo")

# ---------------------------------------------------------------- 06 vazão por execução
fig, ax = plt.subplots(figsize=(7.2, 3.4))
for i, c in enumerate(CONDS):
    for b, dx in [("2411_destino", -0.2), ("1512_destino", 0.2)]:
        v = grupo(b, c, "taxa_Mbps")
        ax.scatter([i + dx] * len(v), v, s=24, color=AMARELO if b.startswith("2411") else AZUL,
                   edgecolor="white", linewidth=0.6, zorder=3)
ax.axhline(3.0, color=TINTA2, linestyle=":", linewidth=0.8)
ax.text(len(CONDS) - 0.5, 3.005, "limite configurado: 3 Mbit/s", fontsize=7, color=TINTA2, ha="right", va="bottom")
ax.set_xticks(range(len(CONDS)), [rotulo(c) for c in CONDS], rotation=30, ha="right", rotation_mode="anchor")
ax.set_ylabel("Vazão do download (Mbit/s)")
ax.set_title("Vazão medida em cada execução com limitador")
ax.legend(handles=[Patch(color=AMARELO, label="Rodada 24/11"), Patch(color=AZUL, label="Rodada 15/12")],
          frameon=False, ncol=2, loc="upper left", fontsize=8)
estilo(ax)
salvar(fig, "06_vazao_por_execucao")

# ---------------------------------------------------------------- 07 rodada 24/11 vs 15/12
fig, ax = plt.subplots(figsize=(7.2, 3.4))
comuns = [c for c in CONDS if grupo("2411_destino", c, "t_processamento_s")]
w = 0.38
for j, (b, cc, nome) in enumerate([("2411_destino", AMARELO, "24/11"), ("1512_destino", AZUL, "15/12")]):
    v = [media(b, c, "t_processamento_s") for c in comuns]
    e = [dp(b, c, "t_processamento_s") for c in comuns]
    ax.bar([i + (j - 0.5) * w for i in range(len(comuns))], v, width=w, yerr=e, color=cc, label=nome,
           edgecolor="white", linewidth=1.5, error_kw={"elinewidth": 0.8, "ecolor": TINTA2, "capsize": 2})
ax.set_xticks(range(len(comuns)), [rotulo(c) for c in comuns])
ax.set_ylabel("Processamento no robô (s)")
ax.set_title("Processamento: rodada de 24/11 × rodada de 15/12 (média ± dp)")
ax.legend(frameon=False)
estilo(ax)
salvar(fig, "07_processamento_rodadas")

# ---------------------------------------------------------------- 08 perda de ping e descartes
fig, axs = plt.subplots(1, 2, figsize=(8.0, 3.4))
c8 = [c for c in CONDS]
for ax, k, tit in [(axs[0], "coletor_perda_ping_pct", "Perda de ping durante a execução (%)"),
                   (axs[1], "coletor_descartes_qdisc", "Pacotes descartados pelo tc")]:
    v = [media("1512_destino", c, k) or 0 for c in c8]
    e = [dp("1512_destino", c, k) for c in c8]
    ax.bar(range(len(c8)), v, yerr=e, color=[cor(c) for c in c8], width=0.7,
           error_kw={"elinewidth": 0.8, "ecolor": TINTA2, "capsize": 2})
    ax.set_xticks(range(len(c8)), [rotulo(c) for c in c8], rotation=35, ha="right", rotation_mode="anchor", fontsize=7)
    ax.set_title(tit, fontsize=9)
    if "descartes" in k:
        ax.set_yscale("log")
    estilo(ax)
salvar(fig, "08_ping_e_descartes")

# ---------------------------------------------------------------- 09 séries do coletor (uma execução por condição)
fig, axs = plt.subplots(3, 3, figsize=(10, 7.2), sharey=True)
for ax, c in zip(axs.flat, CONDS):
    r = next((r for r in ok if r["bloco"] == "1512_destino" and r["condicao"] == c and r["repeticao"] == "1"), None)
    serie = carregar_coletor("1512_destino", r["coletor_csv"]) if r else []
    if not serie:
        ax.set_visible(False)
        continue
    t0 = f(serie[0]["timestamp_epoch"])
    t = [(f(s["timestamp_epoch"]) - t0) / (60 if c == "original" else 1) for s in serie]
    tx = [f(s["tx_Mbps"]) for s in serie]
    proc = [ti for ti, s in zip(t, serie) if s["fase"] == "processando"]
    if proc:
        ax.axvspan(min(proc), max(proc), color=VIOLETA, alpha=0.12, linewidth=0)
    ax.plot(t, tx, color=cor(c) if c != "original" else TINTA, linewidth=1.2)
    ax.set_title(rotulo(c), fontsize=9)
    ax.set_xlabel("tempo (min)" if c == "original" else "tempo (s)", fontsize=7)
    estilo(ax)
for ax in axs[:, 0]:
    ax.set_ylabel("tx do robô (Mbit/s)", fontsize=8)
fig.suptitle("Tráfego saindo do robô a 1 Hz (repetição 1, 3 Mbit/s + 167 ms) — faixa lilás = processando",
             fontsize=10, fontweight="bold")
salvar(fig, "09_serie_temporal_tx")

# ---------------------------------------------------------------- 10 ping ao longo do download
fig, ax = plt.subplots(figsize=(7.2, 3.4))
for c, cc in [("1600/85", AZUL), ("roi:1600/85", LARANJA)]:
    r = next(r for r in ok if r["bloco"] == "1512_destino" and r["condicao"] == c and r["repeticao"] == "1")
    serie = carregar_coletor("1512_destino", r["coletor_csv"])
    t0 = f(serie[0]["timestamp_epoch"])
    pts = [((f(s["timestamp_epoch"]) - t0), f(s["ping_ms"])) for s in serie if s["ping_ok"] == "1" and f(s["ping_ms"])]
    perd = [(f(s["timestamp_epoch"]) - t0) for s in serie if s["ping_ok"] != "1"]
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=cc, linewidth=1.1, label=rotulo(c))
    ax.scatter(perd, [30] * len(perd), marker="|", color=cc, s=40)
ax.axhline(167, color=TINTA2, linestyle=":", linewidth=0.8)
ax.text(2, 175, "atraso emulado (167 ms)", fontsize=7, color=TINTA2)
ax.set_xlabel("tempo desde o pedido (s)")
ax.set_ylabel("RTT do ping (ms)")
ax.set_title("O ping sobe com a fila cheia durante o download (traços = pings perdidos)")
ax.legend(frameon=False, fontsize=8)
estilo(ax)
salvar(fig, "10_ping_durante_download")

# ---------------------------------------------------------------- 11 CPU do robô por fase
fig, ax = plt.subplots(figsize=(7.2, 3.4))
w = 0.38
for j, (fase, cc, nome) in enumerate([("processando", VIOLETA, "gerando o relatório"), ("download", VERDE_AGUA, "durante o download")]):
    v = []
    for c in CONDS:
        vals = []
        for r in ok:
            if r["bloco"] == "1512_destino" and r["condicao"] == c:
                vals += [f(x["cpu_percent"]) for x in carregar_coletor("1512_destino", r["coletor_csv"])
                         if x["fase"] == fase and f(x["cpu_percent"]) is not None]
        v.append(st.mean(vals) if vals else 0)
    ax.bar([i + (j - 0.5) * w for i in range(len(CONDS))], v, width=w, color=cc, label=nome)
ax.axhline(100 / 12, color=TINTA2, linestyle=":", linewidth=0.8)
ax.text(len(CONDS) - 0.5, 100 / 12 + 0.25, "8,3% = 1 de 12 threads (confirmar com nproc)", fontsize=7, color=TINTA2, ha="right")
ax.set_xticks(range(len(CONDS)), [rotulo(c) for c in CONDS], rotation=30, ha="right", rotation_mode="anchor")
ax.set_ylabel("CPU média do robô (%)")
ax.set_title("CPU do robô: o processamento ocupa ~1 núcleo (código single-thread)")
ax.set_ylim(0, 11.5)
ax.legend(frameon=False, fontsize=8, loc="upper left", ncol=2)
estilo(ax)
salvar(fig, "11_cpu_por_fase")

# ---------------------------------------------------------------- 12 diagnóstico de rede (iperf)
diag = glob.glob(os.path.join(RES, "2026-12-15_1527", "diagnostico_2*"))[0]
NOMES = {"A_sem_limite": "sem limite", "B_artigo": "limitador do artigo\n(tbf + netem, fila 140)",
         "C_so_taxa": "só taxa\n(tbf 3 Mbit/s)", "D_so_atraso": "só atraso\n(netem 167 ms)",
         "E_artigo_fila_1000": "artigo,\nfila 1000", "G_destino": "limitador novo\n(só para o PC)"}
linhas_diag = []
for arq in sorted(glob.glob(os.path.join(diag, "*_iperf.json"))):
    chave = os.path.basename(arq).replace("_iperf.json", "")
    d = json.load(open(arq))
    if d.get("error") or chave not in NOMES:
        continue
    serie = [i["sum"]["bits_per_second"] / 1e6 for i in d["intervals"]]
    rtts = [i["streams"][0].get("rtt", 0) / 1000 for i in d["intervals"]]
    linhas_diag.append((chave, d["end"].get("sum_received", d["end"]["sum_sent"])["bits_per_second"] / 1e6,
                        d["end"]["sum_sent"].get("retransmits", 0), serie, rtts))
with open(os.path.join(DAD, "diagnostico_iperf.csv"), "w", newline="", encoding="utf-8") as fo:
    w = csv.writer(fo)
    w.writerow(["configuracao", "vazao_Mbps", "retransmissoes", "rtt_tcp_mediano_ms"])
    for k, v, rt, _, rtts in linhas_diag:
        w.writerow([k, round(v, 3), rt, round(st.median(rtts), 1)])
fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
paleta = [TINTA2, AZUL, LARANJA, VERDE_AGUA, AMARELO, VIOLETA]
for i, (k, v, rt, serie, _) in enumerate(linhas_diag):
    axs[0].barh(i, v, color=paleta[i % 6], height=0.6)
    axs[0].text(v * 1.1, i, f"{v:.2f} Mbit/s", va="center", fontsize=7)
    if k in ("B_artigo", "C_so_taxa", "E_artigo_fila_1000", "G_destino"):
        axs[1].plot(range(1, len(serie) + 1), serie, color=paleta[i % 6], linewidth=1.3,
                    label=NOMES[k].replace("\n", " "), marker="o", markersize=3)
axs[0].set_yticks(range(len(linhas_diag)), [NOMES[k] for k, *_ in linhas_diag], fontsize=7)
axs[0].invert_yaxis()
axs[0].set_xscale("log")
axs[0].set_xlim(1, 400)
axs[0].set_xlabel("Vazão TCP robô → PC (Mbit/s, log)")
axs[0].set_title("iperf3, 20 s por configuração")
estilo(axs[0], "x")
axs[1].set_ylim(0, 13)
axs[1].set_xlabel("segundo do teste")
axs[1].set_ylabel("Mbit/s (lado do envio)")
axs[1].set_title("Segundo a segundo, só as configurações limitadas", fontsize=9)
axs[1].legend(frameon=False, fontsize=6, loc="upper right")
estilo(axs[1], "both")
salvar(fig, "12_diagnostico_rede_iperf")

# ---------------------------------------------------------------- 13 RTT TCP por configuração
fig, ax = plt.subplots(figsize=(7.2, 3.4))
for i, (k, v, rt, serie, rtts) in enumerate(linhas_diag):
    ax.plot(range(1, len(rtts) + 1), rtts, color=paleta[i % 6], linewidth=1.3, marker="o", markersize=3,
            label=NOMES[k].replace("\n", " "))
ax.set_yscale("log")
ax.set_xlabel("segundo do teste iperf3")
ax.set_ylabel("RTT do TCP (ms, log)")
ax.set_title("Atraso visto pelo TCP: a fila do limitador do artigo infla o RTT")
ax.legend(frameon=False, fontsize=6, ncol=2)
estilo(ax, "both")
salvar(fig, "13_diagnostico_rtt_tcp")

# ---------------------------------------------------------------- 14 painel resumo
fig = plt.figure(figsize=(10, 5.4))
gs_h = None
gs = fig.add_gridspec(2, 3, height_ratios=[1, 2.4])
heros = [
    (f"{orig_mb:.0f} → {media('1512_destino', 'roi:600/35', 'tamanho_bytes') / 1048576:.1f} MB", "tamanho do pacote\n(original → ROI 600/35)"),
    (f"{media('1512_destino', 'original', 't_total_s') / 60:.1f} min → {media('1512_destino', 'roi:600/35', 't_total_s'):.0f} s",
     "entrega a 3 Mbit/s + 167 ms\n(original → ROI 600/35)"),
    (f"{min(min(grupo('1512_destino', c, 'taxa_Mbps')) for c in CONDS):.2f}–{max(max(grupo('1512_destino', c, 'taxa_Mbps')) for c in CONDS):.2f}",
     "Mbit/s em todas as execuções\ncom limitador (15/12)"),
]
for i, (num, txt) in enumerate(heros):
    ax = fig.add_subplot(gs[0, i])
    ax.axis("off")
    ax.text(0.5, 0.58, num, ha="center", va="center", fontsize=17, fontweight="bold", color=TINTA)
    ax.text(0.5, 0.22, txt, ha="center", va="center", fontsize=9, color=TINTA2)
ax = fig.add_subplot(gs[1, :])
tot = [media("1512_destino", c, "t_total_s") for c in CONDS]
ax.bar(range(len(CONDS)), tot, color=[cor(c) for c in CONDS], width=0.7)
for i, v in enumerate(tot):
    ax.text(i, v * 1.12, f"{v / 60:.1f} min" if v >= 120 else f"{v:.0f} s", ha="center", fontsize=8)
ax.set_yscale("log")
ax.set_ylim(10, 8000)
ax.set_xticks(range(len(CONDS)), [rotulo(c) for c in CONDS])
ax.set_ylabel("Tempo total (s, log)")
ax.set_title("Tempo total de entrega do relatório — ANYmal d021, enlace emulado da planta")
estilo(ax)
fig.suptitle("Compressão dos relatórios de inspeção do ANYmal — resumo", fontsize=12, fontweight="bold")
salvar(fig, "00_painel_resumo")
print("pronto:", FIG)
