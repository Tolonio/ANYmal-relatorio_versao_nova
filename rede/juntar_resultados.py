"""
Junta os blocos de uma rodada do rede/rodar_tudo.sh numa tabela só (só biblioteca padrão).

    python3 rede/juntar_resultados.py resultados/2026-12-15_1530

Lê <pasta>/<bloco>/resumo.csv (destino, sem_limite, artigo) e, se existir,
resultados/exp_2026-05-20/resumo.csv (rodada anterior, para comparar).
Escreve <pasta>/resumo_geral.md e <pasta>/resumo_geral.csv.
"""

import csv
import os
import re
import sys

ORDEM_BLOCOS = ["destino", "sem_limite", "artigo"]
NOME_BLOCO = {
    "destino": "3 Mbit/s + 167 ms só para o PC (principal)",
    "sem_limite": "sem limite (rede local do laboratório)",
    "artigo": "limitador antigo do artigo (interface toda)",
    "exp_2026-05-20": "rodada anterior (24/11, limitador destino)",
}


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def tempo(s):
    if s is None:
        return "-"
    return f"{s / 60:.1f} min" if s >= 90 else f"{s:.1f} s"


def ler_resumo(caminho):
    with open(caminho, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ping_medio(pasta, bloco):
    try:
        with open(os.path.join(pasta, "tc", f"ping_{bloco}.txt"), encoding="utf-8") as f:
            m = re.search(r"= [\d.]+/([\d.]+)/", f.read())
        return float(m.group(1)) if m else None
    except OSError:
        return None


def main(pasta):
    blocos = [b for b in ORDEM_BLOCOS if os.path.isfile(os.path.join(pasta, b, "resumo.csv"))]
    blocos += sorted(b for b in os.listdir(pasta)
                     if b not in blocos and os.path.isfile(os.path.join(pasta, b, "resumo.csv")))
    fontes = [(b, os.path.join(pasta, b, "resumo.csv")) for b in blocos]
    anterior = os.path.join(os.path.dirname(os.path.abspath(pasta)), "exp_2026-05-20", "resumo.csv")
    if os.path.isfile(anterior):
        fontes.append(("exp_2026-05-20", anterior))
    if not fontes:
        print("Nenhum resumo.csv encontrado em", pasta)
        return 1

    linhas_csv = []
    md = [f"# Resumo geral — {os.path.basename(os.path.abspath(pasta))}", ""]
    for bloco, caminho in fontes:
        linhas = ler_resumo(caminho)
        orig = next((num(l.get("tamanho_bytes_media")) for l in linhas if l["condicao"] == "original"), None)
        md.append(f"## {bloco}: {NOME_BLOCO.get(bloco, bloco)}")
        p = ping_medio(pasta, bloco)
        if p is not None:
            md.append(f"RTT médio notebook <-> robô: {p:.1f} ms")
        md += ["", "| Condição | n | MB | % do original | Processamento | Transferência | Total | Mbit/s |",
               "|---|---|---|---|---|---|---|---|"]
        for l in linhas:
            mb = num(l.get("tamanho_bytes_media"))
            pct = f"{100 * mb / orig:.1f}%" if mb and orig else "-"
            proc, tra = num(l.get("t_processamento_s_media")), num(l.get("t_transferencia_s_media"))
            tot = num(l.get("t_total_s_media"))
            taxa = num(l.get("taxa_Mbps_media"))
            md.append(f"| {l['condicao']} | {l.get('n_ok', '')} | {mb / 1048576:.2f} | {pct} | {tempo(proc)} | "
                      f"{tempo(tra)} | {tempo(tot)} | {taxa:.3f} |" if mb is not None and taxa is not None
                      else f"| {l['condicao']} | {l.get('n_ok', 0)} | - | - | - | - | - | - |")
            linhas_csv.append({"bloco": bloco, **l})
        md.append("")

    with open(os.path.join(pasta, "resumo_geral.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    campos = ["bloco"] + sorted({k for l in linhas_csv for k in l if k != "bloco"},
                                key=lambda k: (k != "condicao", k))
    with open(os.path.join(pasta, "resumo_geral.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(linhas_csv)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1]))
