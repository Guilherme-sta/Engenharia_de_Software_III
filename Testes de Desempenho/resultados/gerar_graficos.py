"""
Gera os gráficos do relatório a partir dos CSV do Locust (nada digitado à mão).

  graficos/<parte>_p95_por_patamar.png      p95 por patamar (média das 3 repetições, barra = mín.–máx.)
  graficos/<parte>_reqs_por_patamar.png     req/s por patamar
  graficos/<parte>_falhas_por_patamar.png   % de falhas por patamar
      <parte> = desafioB e projeto
  graficos/desafioA_estresse_usuarios_p95_rN.png
      usuários ao longo do tempo (painel de cima) e p95 da janela de 10 s por endpoint
      (painel de baixo), do _stats_history.csv do estresse do Desafio A. Dois painéis com o
      mesmo eixo de tempo, em vez de um gráfico com dois eixos y.

Uso (na pasta "Testes de Desempenho"):  python resultados/gerar_graficos.py
"""
import csv
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RES = Path(__file__).resolve().parent
OUT = RES / "graficos"
TEXTO, TEXTO2, GRADE = "#191919", "#666666", "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]   # ordem fixa da paleta categórica
META = "#666666"

plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRADE, "axes.labelcolor": TEXTO2,
                     "xtick.color": TEXTO2, "ytick.color": TEXTO2, "axes.titlecolor": TEXTO,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130})

PARTES = {
    "desafioB": {"pasta": "pacote-B", "prefixo": "desafio_",
                 "fases": [("verif1", "1 u\nverificação"), ("ref5", "5 u\nreferência"), ("carga20", "20 u\ncarga"),
                           ("estresse50", "50 u\nestresse 1"), ("estresse100", "100 u\nestresse 2"),
                           ("recuperacao20", "20 u\nrecuperação")],
                 "meta_p95": 500, "meta_falhas": 1.0, "titulo": "Desafio B – consulta de minicursos"},
    "projeto": {"pasta": "projeto-anterior", "prefixo": "reservas_",
                "fases": [("carga30", "30 u\ncarga"), ("estresse60", "60 u\nestresse 1"),
                          ("estresse120", "120 u\nestresse 2"), ("recuperacao30", "30 u\nrecuperação")],
                "meta_p95": 500, "meta_falhas": 0.5, "titulo": "Projeto anterior – reserva de laboratórios"},
}


def agregado(pref):
    p = Path(f"{pref}_stats.csv")
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["Name"] == "Aggregated":
                req = int(row["Request Count"])
                return {"p95": float(row["95%"]) if row["95%"] != "N/A" else None,
                        "req_s": float(row["Requests/s"]),
                        "falhas": 100.0 * int(row["Failure Count"]) / req if req else 0.0}
    return None


def barras(ax, rotulos, valores, meta=None, rotulo_meta=None, fmt="{:.0f}"):
    medias, erros_baixo, erros_cima = [], [], []
    for vals in valores:
        vals = [v for v in vals if v is not None]
        m = statistics.mean(vals) if vals else 0
        medias.append(m)
        erros_baixo.append(m - min(vals) if vals else 0)
        erros_cima.append(max(vals) - m if vals else 0)
    x = range(len(rotulos))
    ax.bar(x, medias, width=0.6, color=SERIES[0], edgecolor="white", linewidth=2, zorder=2)
    ax.errorbar(x, medias, yerr=[erros_baixo, erros_cima], fmt="none", ecolor=TEXTO, elinewidth=1.2,
                capsize=4, zorder=3)
    for i, m in enumerate(medias):
        ax.annotate(fmt.format(m), (i, m + erros_cima[i]), xytext=(0, 4), textcoords="offset points",
                    ha="center", va="bottom", color=TEXTO, fontsize=9)
    if meta is not None:
        ax.axhline(meta, color=META, linestyle="--", linewidth=1.2, zorder=1)
        ax.annotate(rotulo_meta, (-0.45, meta), xytext=(0, 3), textcoords="offset points", ha="left",
                    va="bottom", color=TEXTO2, fontsize=9, zorder=5,
                    bbox={"boxstyle": "square,pad=0.1", "facecolor": "white", "edgecolor": "none"})
    ax.set_xticks(list(x), rotulos)
    ax.yaxis.grid(True, color=GRADE, zorder=0)
    ax.set_axisbelow(True)


def graficos_patamares(chave, cfg):
    dados = []
    for fase, rot in cfg["fases"]:
        reps = [agregado(RES / cfg["pasta"] / f"{cfg['prefixo']}{fase}_r{r}") for r in (1, 2, 3)]
        reps = [x for x in reps if x]
        if reps:
            dados.append((rot, reps))
    if not dados:
        return
    rotulos = [d[0] for d in dados]
    for metrica, ylabel, meta, rot_meta, nome, fmt in [
        ("p95", "p95 (ms)", cfg["meta_p95"], f"meta p95 ≤ {cfg['meta_p95']} ms", "p95", "{:.0f}"),
        ("req_s", "requisições por segundo", None, None, "reqs", "{:.1f}"),
        ("falhas", "% de falhas", cfg["meta_falhas"], f"meta ≤ {cfg['meta_falhas']} %", "falhas", "{:.1f}"),
    ]:
        fig, ax = plt.subplots(figsize=(8, 4.2))
        barras(ax, rotulos, [[r[metrica] for r in reps] for _, reps in dados], meta, rot_meta, fmt)
        ax.set_ylabel(ylabel)
        ax.set_title(f"{cfg['titulo']}: {ylabel} por patamar\nmédia das 3 repetições; traço = mín.–máx.",
                     loc="left", fontsize=11)
        fig.tight_layout()
        fig.savefig(OUT / f"{chave}_{nome}_por_patamar.png")
        plt.close(fig)


def grafico_desafio_a(execucao, titulo, saida, mostrar_criterio=True):
    """Usuários (em cima), p95 da janela de 10 s por endpoint (meio) e, se houver
    <execução>_recursos.csv, a CPU da máquina (embaixo), no mesmo eixo de tempo."""
    p = RES / "pacote-A" / f"{execucao}_stats_history.csv"
    if not p.exists():
        return
    with open(p, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    t0 = int(linhas[0]["Timestamp"])
    rec_csv = RES / "pacote-A" / f"{execucao}_recursos.csv"
    recursos = list(csv.DictReader(open(rec_csv, encoding="utf-8"))) if rec_csv.exists() else []
    eps = [("GET /api/disciplinas", "oferta"), ("POST /api/matriculas", "matrícula"),
           ("GET /api/matriculas/[id]/comprovante", "comprovante")]
    if recursos:
        fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(9, 7.5), sharex=True,
                                         gridspec_kw={"height_ratios": [1, 2.2, 1]})
    else:
        fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, gridspec_kw={"height_ratios": [1, 2.2]})
    agg = [l for l in linhas if l["Name"] == "Aggregated"]
    a1.step([int(l["Timestamp"]) - t0 for l in agg], [int(l["User Count"]) for l in agg], where="post",
            color=TEXTO2, linewidth=2)
    a1.set_ylabel("usuários")
    a1.yaxis.grid(True, color=GRADE)
    a1.set_title(titulo, loc="left", fontsize=11)
    for i, (nome, rot) in enumerate(eps):
        serie = [(int(l["Timestamp"]) - t0, float(l["95%"])) for l in linhas
                 if l["Name"] == nome and l["95%"] not in ("N/A", "")]
        if serie:
            a2.plot(*zip(*serie), color=SERIES[i], linewidth=2, label=rot)
            if rot == "comprovante":   # só o endpoint que se destaca leva rótulo direto (os outros se sobrepõem)
                a2.annotate(rot, serie[-1], xytext=(4, 0), textcoords="offset points", color=TEXTO, fontsize=9,
                        va="center")
    linhas_ref = [(800, "meta geral 800 ms"), (1500, "meta comprovante 1500 ms")]
    if mostrar_criterio:
        linhas_ref.append((2000, "critério de parada 2000 ms"))
    for lim, rot in linhas_ref:
        a2.axhline(lim, color=META, linestyle="--" if lim < 2000 else ":", linewidth=1)
        a2.annotate(rot, (0, lim), xytext=(2, 3), textcoords="offset points", color=TEXTO2, fontsize=8)
    a2.set_ylabel("p95 janela 10 s (ms)")
    a2.yaxis.grid(True, color=GRADE)
    a2.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 0.93))
    ultimo = a2
    if recursos:
        a3.plot([int(r["timestamp"]) - t0 for r in recursos], [float(r["cpu_maquina_pct"]) for r in recursos],
                color=TEXTO2, linewidth=1.5)
        a3.set_ylabel("CPU máquina (%)")
        a3.set_ylim(0, 100)
        a3.yaxis.grid(True, color=GRADE)
        ultimo = a3
    ultimo.set_xlabel("tempo desde o início (s)")
    fig.tight_layout()
    fig.savefig(OUT / saida)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    for chave, cfg in PARTES.items():
        graficos_patamares(chave, cfg)
    for rep in (1, 2, 3):
        grafico_desafio_a(f"desafio_estresse_r{rep}",
                          f"Desafio A – estresse (r{rep}): usuários e p95 da janela de 10 s por endpoint",
                          f"desafioA_estresse_usuarios_p95_r{rep}.png")
        grafico_desafio_a(f"desafio_carga_completa_r{rep}",
                          f"Desafio A – carga completa, 100 alunos por 2 min (r{rep}), sem interrupção",
                          f"desafioA_carga_completa_usuarios_p95_r{rep}.png", mostrar_criterio=False)
        grafico_desafio_a(f"desafio_pico_completo_r{rep}",
                          f"Desafio A – pico completo 0→200→20 (r{rep}): recuperação após a descida",
                          f"desafioA_pico_completo_usuarios_p95_r{rep}.png", mostrar_criterio=False)
    print("gráficos em", OUT)
    for p in sorted(OUT.glob("*.png")):
        print(" -", p.name)


if __name__ == "__main__":
    main()
