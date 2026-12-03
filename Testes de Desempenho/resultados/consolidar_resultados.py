"""
Consolida os resultados das execuções do Trabalho 1 a partir dos arquivos que o Locust gerou.
Nenhum número é digitado à mão: tudo sai dos *_stats.csv, *_stats_history.csv, *_failures.csv,
*_criterio.json, *_integridade.json e de execucoes.jsonl (registro do executar_bateria.py).

Gera:
  registro_execucoes.md     uma linha por execução
  registro_resultados.csv   mesmas execuções no formato de 04_Modelos/Modelo_Registro_Resultados_Desempenho.csv
  tabelas_resumo.md         médias das 3 repetições (mín.-máx.), degradação por endpoint,
                            recuperação, integridade e comparação com o kit

Uso (na pasta "Testes de Desempenho"):
  python resultados/consolidar_resultados.py [--kit <pasta ESIII_Testes_Funcionais>]
  (--kit só é necessário uma vez, para extrair os números dos HTML de referência do professor
   para resultados/pacote-A/referencia_kit.json)
"""
import argparse
import csv
import json
import re
import statistics
from collections import OrderedDict, defaultdict
from datetime import datetime
from pathlib import Path

RES = Path(__file__).resolve().parent
BASE = RES.parent

# ---------------------------------------------------------------------------- metas (plano)
METAS = {
    "Exemplo A": {"p95": 500, "falhas_pct": 1.0, "endpoints": {"GET /api/relatorio/vendas": 2000}},
    "Desafio A": {"p95": 800, "falhas_pct": 1.0, "falhas_estrita": True,
                  "endpoints": {"GET /api/matriculas/[id]/comprovante": 1500}},
    "Exemplo B": {"p95": 500, "falhas_pct": 1.0, "endpoints": {}},
    "Desafio B": {"p95": 500, "falhas_pct": 1.0, "endpoints": {}},
    "Projeto anterior": {"p95": 500, "falhas_pct": 0.5,
                         "endpoints": {"GET /laboratorios/": 300, "POST /reservas/": 800}},
}
# limite usado para dizer "a partir de quantos usuários o endpoint piora" (degradação)
LIMITE_ENDPOINT_DESAFIO_A = {"GET /api/disciplinas": 800, "POST /api/matriculas": 800,
                             "GET /api/matriculas/[id]/comprovante": 1500}
ORDEM_FASES = {"carga": 0, "carga_completa": 0.5, "pico": 1, "pico_completo": 1.5, "estresse": 2, "verif1": 0, "ref5": 1, "carga20": 2, "estresse50": 3,
               "estresse100": 4, "recuperacao20": 5, "carga30": 0, "estresse60": 1, "estresse120": 2,
               "recuperacao30": 3}
NOME_FASE = {"verif1": "Verificação inicial (1 u)", "ref5": "Referência (5 u)", "carga20": "Carga nominal (20 u)",
             "estresse50": "Estresse 1 (50 u)", "estresse100": "Estresse 2 (100 u)",
             "recuperacao20": "Recuperação (20 u)", "carga30": "Carga (30 u)", "estresse60": "Estresse 1 (60 u)",
             "estresse120": "Estresse 2 (120 u)", "recuperacao30": "Recuperação (30 u)",
             "carga": "Carga (100 alunos) – original, interrompida", "pico": "Pico (0→200) – original, interrompido",
             "carga_completa": "Carga (100 alunos, 2 min) – completa, sem interrupção",
             "pico_completo": "Pico (0→200 em 10 s, desce p/ 20) – completo, sem interrupção",
             "estresse": "Estresse (+50 a cada 30 s até 400)"}


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def ler_csv(caminho):
    if not caminho.exists():
        return []
    with open(caminho, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ler_json(caminho):
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else {}


# ---------------------------------------------------------------------------- leitura
def carregar_execucoes():
    regs = [json.loads(l) for l in (RES / "execucoes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    por_nome = OrderedDict()
    substituidas = defaultdict(list)
    for r in regs:
        if r["nome"] in por_nome:
            substituidas[r["nome"]].append(por_nome[r["nome"]])
        por_nome[r["nome"]] = r
    execs = []
    for r in por_nome.values():
        e = analisar(r)
        e["substituidas"] = substituidas.get(r["nome"], [])
        execs.append(e)
    return execs


def analisar(reg):
    pref = BASE / reg["arquivos"]
    stats = {row["Name"]: row for row in ler_csv(Path(f"{pref}_stats.csv"))}
    hist = ler_csv(Path(f"{pref}_stats_history.csv"))
    falhas = ler_csv(Path(f"{pref}_failures.csv"))
    agg = stats.get("Aggregated", {})
    req = int(agg.get("Request Count", 0) or 0)
    fal = int(agg.get("Failure Count", 0) or 0)
    hist_agg = [h for h in hist if h["Name"] == "Aggregated"]
    ts_com_usuarios = [int(h["Timestamp"]) for h in hist_agg if int(h["User Count"]) > 0]
    e = dict(reg)
    e.update(
        prefixo=pref,
        requisicoes=req,
        falhas=fal,
        falhas_pct=100.0 * fal / req if req else 0.0,
        req_s=num(agg.get("Requests/s")),
        p50=num(agg.get("50%")), p95=num(agg.get("95%")), p99=num(agg.get("99%")),
        usuarios_max=max((int(h["User Count"]) for h in hist_agg), default=0),
        duracao_teste_s=(max(ts_com_usuarios) - min(ts_com_usuarios) + 1) if ts_com_usuarios else 0,
        endpoints={n: {"req": int(r["Request Count"]), "falhas": int(r["Failure Count"]), "p95": num(r["95%"]),
                       "p50": num(r["50%"]), "req_s": num(r["Requests/s"])}
                   for n, r in stats.items() if n != "Aggregated"},
        hist=hist,
        falhas_lista=[(f["Name"], f["Error"], int(f["Occurrences"])) for f in falhas],
        n503=sum(int(f["Occurrences"]) for f in falhas if "503" in f["Error"]),
        criterio=ler_json(Path(f"{pref}_criterio.json")),
        integridade=ler_json(Path(f"{pref}_integridade.json")),
    )
    e["decisao"], e["justificativa"] = decidir(e)
    return e


def decidir(e):
    m = METAS[e["parte"]]
    motivos = []
    if e["requisicoes"] == 0:
        return "inconclusivo", "nenhuma requisição registrada"
    if e["criterio"].get("interrompido"):
        motivos.append(f"interrompido pelo critério do guia ({e['criterio']['motivo']})")
    if e["p95"] is not None and e["p95"] > m["p95"]:
        motivos.append(f"p95 geral {e['p95']:.0f} ms > {m['p95']} ms")
    lim_f = m["falhas_pct"]
    if (e["falhas_pct"] >= lim_f) if m.get("falhas_estrita") else (e["falhas_pct"] > lim_f):
        motivos.append(f"falhas {e['falhas_pct']:.2f} % (meta {'<' if m.get('falhas_estrita') else '≤'} {lim_f} %)")
    for ep, lim in m["endpoints"].items():
        p = e["endpoints"].get(ep, {}).get("p95")
        if p is not None and p > lim:
            motivos.append(f"p95 {ep} {p:.0f} ms > {lim} ms")
    integ = e["integridade"]
    if e["parte"] == "Desafio A" and integ.get("integridade", {}).get("disciplinas_com_vagas_negativas"):
        motivos.append("VAGAS NEGATIVAS")
    if e["parte"] == "Projeto anterior" and integ.get("reservas_perdidas"):
        motivos.append(f"{integ['reservas_perdidas']} reserva(s) confirmada(s) e não gravada(s)")
    if motivos:
        return "nao atende", "; ".join(motivos)
    return "atende", "todas as metas do plano atendidas"


# ---------------------------------------------------------------------------- análises
def hist_endpoint(e, nome):
    return [h for h in e["hist"] if h["Name"] == nome and h["95%"] not in ("N/A", "")]


def degradacao(e, limites, consecutivos=3):
    """Primeiro instante em que o p95 da janela de 10 s de cada endpoint passa do limite por
    `consecutivos` segundos seguidos, com o nº de usuários naquele instante."""
    t0 = min((int(h["Timestamp"]) for h in e["hist"]), default=0)
    saida = {}
    for nome, lim in limites.items():
        seguidos = 0
        saida[nome] = None
        for h in hist_endpoint(e, nome):
            if num(h["95%"]) > lim:
                seguidos += 1
                if seguidos == consecutivos:
                    saida[nome] = {"t_s": int(h["Timestamp"]) - t0, "usuarios": int(h["User Count"]),
                                   "p95_janela": num(h["95%"])}
                    break
            else:
                seguidos = 0
    return saida


def p95_por_degrau(e, nomes):
    """p95 da janela de 10 s no ÚLTIMO segundo de cada nº de usuários (fim do degrau)."""
    por_usuarios = OrderedDict()
    maximo = 0
    for h in e["hist"]:
        u = int(h["User Count"])
        if u < maximo:      # usuários diminuindo = encerramento (ou fim do pico): fora dos degraus
            break
        maximo = u
        if h["Name"] in nomes and h["95%"] not in ("N/A", ""):
            por_usuarios.setdefault(int(h["User Count"]), {})[h["Name"]] = num(h["95%"])
    # só os patamares mantidos por >= 5 s (descarta contagens de passagem durante a rampa)
    segundos = defaultdict(int)
    for h in e["hist"]:
        if h["Name"] == "Aggregated":
            segundos[int(h["User Count"])] += 1
    return OrderedDict((u, v) for u, v in por_usuarios.items() if segundos[u] >= 5)


def recuperacao(e, meta_p95, meta_falhas_pct, limite_s):
    agg = [h for h in e["hist"] if h["Name"] == "Aggregated"]
    if not agg:
        return None
    t0 = int(agg[0]["Timestamp"])
    serie = []
    for i, h in enumerate(agg):
        t = int(h["Timestamp"])
        antes = [a for a in agg[:i + 1] if int(a["Timestamp"]) <= t - 10]
        r0 = int(antes[-1]["Total Request Count"]) if antes else 0
        f0 = int(antes[-1]["Total Failure Count"]) if antes else 0
        dr = int(h["Total Request Count"]) - r0
        df = int(h["Total Failure Count"]) - f0
        p95 = num(h["95%"])
        if dr == 0 or not p95:     # 0 = Locust ainda sem amostra na janela
            continue
        serie.append((t - t0, p95, 100.0 * df / dr))
    if not serie:
        return None
    ok_desde = None
    for t, p95, fp in reversed(serie):
        if p95 <= meta_p95 and fp <= meta_falhas_pct:
            ok_desde = t
        else:
            break
    primeira = serie[0]
    return {"primeira_janela": {"t_s": primeira[0], "p95": primeira[1], "falhas_pct": round(primeira[2], 2)},
            "dentro_da_meta_desde_s": ok_desde, "limite_s": limite_s,
            "recuperou": ok_desde is not None and ok_desde <= limite_s,
            "pior_p95_janela": max(s[1] for s in serie), "pior_falhas_janela_pct": round(max(s[2] for s in serie), 2)}


def recuperacao_pico(e, meta_p95=800, meta_comp=1500, meta_falhas_pct=1.0):
    """Pico completo: a partir da descida (usuários caem do máximo para 20), em quanto tempo a janela
    de 10 s volta às metas (p95 geral, p95 do comprovante e erros técnicos) e fica lá até o fim."""
    comp = "GET /api/matriculas/[id]/comprovante"
    agg = [h for h in e["hist"] if h["Name"] == "Aggregated"]
    if not agg:
        return None
    t0 = int(agg[0]["Timestamp"])
    maximo = max(int(h["User Count"]) for h in agg)
    i_max = next(i for i, h in enumerate(agg) if int(h["User Count"]) == maximo)
    i_desc = next((i for i in range(i_max, len(agg)) if int(agg[i]["User Count"]) < maximo), None)
    if i_desc is None:
        return None
    t_desc = int(agg[i_desc]["Timestamp"])
    # fim da fase de 20 usuários: antes do encerramento (usuários caindo de 20 para 0)
    fim = max((int(h["Timestamp"]) for h in agg[i_desc:] if int(h["User Count"]) >= 20), default=t_desc)
    comp_p95 = {int(h["Timestamp"]): num(h["95%"]) for h in e["hist"] if h["Name"] == comp and h["95%"] not in ("N/A", "")}
    serie = []
    for i, h in enumerate(agg):
        t = int(h["Timestamp"])
        if t < t_desc or t > fim:
            continue
        antes = [a for a in agg[:i + 1] if int(a["Timestamp"]) <= t - 10]
        dr = int(h["Total Request Count"]) - (int(antes[-1]["Total Request Count"]) if antes else 0)
        df = int(h["Total Failure Count"]) - (int(antes[-1]["Total Failure Count"]) if antes else 0)
        p95 = num(h["95%"])
        if not dr or not p95:
            continue
        serie.append((t - t_desc, p95, comp_p95.get(t), 100.0 * df / dr, int(h["User Count"])))
    ok_desde = None
    for t, p95, pc, fp, _ in reversed(serie):
        if p95 <= meta_p95 and (pc is None or pc <= meta_comp) and fp < meta_falhas_pct:
            ok_desde = t
        else:
            break
    ultimo_comp_acima = max((t for t, _, pc, _, _ in serie if pc is not None and pc > meta_comp), default=None)
    return {"descida_em_t_s": t_desc - t0, "usuarios_max": maximo, "fase_20u_s": fim - t_desc,
            "dentro_da_meta_desde_s": ok_desde, "ultimo_comprovante_acima_meta_s": ultimo_comp_acima,
            "primeira": serie[0] if serie else None, "ultima": serie[-1] if serie else None}


def intervalo_apos(execs, e, nome_anterior):
    ant = next((x for x in execs if x["nome"] == nome_anterior), None)
    if not ant:
        return None
    return (datetime.fromisoformat(e["inicio"]) - datetime.fromisoformat(ant["fim"])).total_seconds()


# ---------------------------------------------------------------------------- formatação
def f0(v):
    return "–" if v is None else f"{v:.0f}"


def f1(v):
    return "–" if v is None else f"{v:.1f}"


def f2(v):
    return "–" if v is None else f"{v:.2f}"


def media_faixa(vals, fmt=f0):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "–"
    if len(vals) == 1:
        return fmt(vals[0])
    return f"{fmt(statistics.mean(vals))} ({fmt(min(vals))}–{fmt(max(vals))})"


def interrupcao_txt(e):
    c = e["criterio"]
    if c.get("interrompido"):
        return (f"sim: {c['motivo']} (t={c['tempo_decorrido_s']} s, {c['usuarios_no_momento']} u)")
    if c.get("ativo") is False:
        return ("não (critério desligado; condição seria atingida em t="
                f"{c['tempo_decorrido_s']} s, {c['usuarios_no_momento']} u)" if c.get("condicao_atingida")
                else "não (critério desligado)")
    return "não"


def contagem_negocio(e):
    i = e["integridade"]
    if e["parte"] != "Desafio A" or not i:
        return ""
    return f"{i.get('total_201', 0)}/{i.get('total_409', 0)}/{i.get('total_422', 0)}"


def observacoes(e, execs):
    obs = []
    c = e["criterio"]
    if c.get("interrompido"):
        obs.append(f"INTERROMPIDA pelo critério: {c['motivo']} em t = {c['tempo_decorrido_s']} s com "
                   f"{c['usuarios_no_momento']} usuários")
    elif c.get("ativo") is False:
        obs.append("critério de parada DESLIGADO (CRITERIO_PARADA=0)"
                   + (f"; a condição seria atingida em t = {c['tempo_decorrido_s']} s com "
                      f"{c['usuarios_no_momento']} usuários" if c.get("condicao_atingida") else ""))
    rec = e.get("recursos")
    if rec:
        obs.append(f"CPU máquina pico {rec['cpu_maquina_pico_pct']} % (média {rec['cpu_maquina_media_pct']} %), "
                   f"memória pico {rec['memoria_pico_pct']} % ({rec['memoria_pico_gb']} GB); "
                   f"CPU servidor pico {rec['cpu_servidor_pico_pct']} %")
    if e["n503"]:
        obs.append(f"{e['n503']} respostas 503")
    outras = [(n, err, k) for n, err, k in e["falhas_lista"] if "503" not in err]
    for n, err, k in outras[:3]:
        obs.append(f"{k}x {n}: {err[:70]}")
    i = e["integridade"]
    if e["parte"] == "Desafio A" and i.get("integridade"):
        neg = i["integridade"].get("disciplinas_com_vagas_negativas")
        div = i["integridade"].get("divergencias")
        obs.append("vagas negativas: " + ("SIM " + str(neg) if neg else "nenhuma"))
        if div:
            obs.append(f"vagas consumidas ≠ 201 contados: {div}")
    if e["parte"] == "Projeto anterior" and i:
        obs.append(f"201 = {i.get('reservas_confirmadas_201')}, novas no JSON = {i.get('reservas_novas_no_arquivo')}"
                   f", perdidas = {i.get('reservas_perdidas')}")
        if i.get("reservas_no_arquivo_inicio"):
            obs.append(f"JSON já tinha {i['reservas_no_arquivo_inicio']} reservas no início")
    if e["tipo"].startswith("recuperacao"):
        anterior = e["nome"].replace(e["tipo"], "estresse100" if e["parte"] == "Desafio B" else "estresse120")
        gap = intervalo_apos(execs, e, anterior)
        if gap is not None:
            obs.append(f"iniciada {gap:.0f} s após o fim do estresse 2 (mesmo servidor)")
    if e["substituidas"]:
        obs.append(f"repetida: {len(e['substituidas'])} tentativa(s) anterior(es) descartada(s)")
    if e["codigo_saida"] not in (0, 1):
        obs.append(f"Locust saiu com código {e['codigo_saida']}")
    return "; ".join(obs) or "–"


# ---------------------------------------------------------------------------- saídas
def escrever_registro_md(execs):
    linhas = [
        "# Registro das execuções (Trabalho 1)",
        "",
        "Gerado por `consolidar_resultados.py` a partir dos CSV/JSON do Locust. Uma linha por execução.",
        "Métricas do agregado (todas as requisições da execução, incluindo a rampa). Tempos em ms.",
        "\"Duração\" = segundos com usuários ativos no `_stats_history.csv`; o tempo de relógio de cada",
        "execução está em `execucoes.jsonl`. No Desafio A, 409/422 são respostas de regra de negócio",
        "(marcadas como sucesso) e a coluna 201/409/422 traz as contagens.",
        "",
        "| Parte | Teste/fase | Rep. | Data e hora | Usuários (máx.) | Duração (s) | Requisições | req/s | p50 | p95 "
        "| p99 | % falhas | 201/409/422 | Arquivos | Decisão | Observações |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for e in execs:
        arq = e["arquivos"].replace("resultados/", "")
        linhas.append(
            f"| {e['parte']} | {e['tipo']} | {e['repeticao']} | {e['inicio'].replace('T', ' ')} | {e['usuarios_max']} "
            f"| {e['duracao_teste_s']} | {e['requisicoes']} | {f1(e['req_s'])} | {f0(e['p50'])} | {f0(e['p95'])} "
            f"| {f0(e['p99'])} | {f2(e['falhas_pct'])} | {contagem_negocio(e) or '–'} "
            f"| [{Path(arq).name}.html]({arq}.html) / `_stats.csv` | {e['decisao']} | {observacoes(e, execs)} |")
    (RES / "registro_execucoes.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")


def escrever_registro_csv(execs):
    cenarios = {"Exemplo A": "Exemplo A - Semana do Cliente", "Desafio A": "Desafio A - matricula",
                "Exemplo B": "Exemplo B - catalogo", "Desafio B": "Desafio B - minicursos",
                "Projeto anterior": "Projeto anterior - reserva de laboratorios"}
    with open(RES / "registro_resultados.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cenario", "execucao", "data", "tipo_teste", "usuarios", "ritmo_r", "duracao_s", "requisicoes",
                    "p50_ms", "p95_ms", "req_s", "falhas_pct", "decisao", "justificativa"])
        for e in execs:
            cmd = e["comando"].split()
            ritmo = cmd[cmd.index("-r") + 1] if "-r" in cmd else "shape"
            w.writerow([cenarios[e["parte"]], f"r{e['repeticao']}", e["inicio"][:10], e["tipo"], e["usuarios_max"],
                        ritmo, e["duracao_teste_s"], e["requisicoes"], f0(e["p50"]), f0(e["p95"]), f2(e["req_s"]),
                        f2(e["falhas_pct"]), e["decisao"], e["justificativa"]])


def tabela_patamares(execs, parte, endpoints=(), extra=None):
    grupos = defaultdict(list)
    for e in execs:
        if e["parte"] == parte:
            grupos[e["tipo"]].append(e)
    cab = ["Patamar", "Rep.", "Usuários (máx.)", "p95 geral (ms)", "req/s", "% falhas"]
    cab += [f"p95 {n} (ms)" for n in endpoints]
    if extra:
        cab += [c for c, _ in extra]
    cab += ["Interrompidas", "Decisão (r1/r2/r3)"]
    out = ["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)]
    for tipo in sorted(grupos, key=lambda t: ORDEM_FASES.get(t, 99)):
        g = sorted(grupos[tipo], key=lambda e: e["repeticao"])
        cel = [NOME_FASE.get(tipo, tipo), str(len(g)), media_faixa([e["usuarios_max"] for e in g]),
               media_faixa([e["p95"] for e in g]), media_faixa([e["req_s"] for e in g], f1),
               media_faixa([e["falhas_pct"] for e in g], f2)]
        cel += [media_faixa([e["endpoints"].get(n, {}).get("p95") for e in g]) for n in endpoints]
        if extra:
            cel += [fn(g) for _, fn in extra]
        cel += [str(sum(bool(e["criterio"].get("interrompido")) for e in g)),
                " / ".join(e["decisao"] for e in g)]
        out.append("| " + " | ".join(cel) + " |")
    return out


def escrever_tabelas(execs, ref_kit):
    L = ["# Tabelas-resumo (geradas a partir dos CSV do Locust)", "",
         "Gerado por `consolidar_resultados.py`. Valores = **média das repetições (mín.–máx.)**. "
         "p95 e req/s do agregado de cada execução (inclui a rampa). % falhas = falhas técnicas / requisições.",
         ""]

    # ---------------- Exemplo A
    exA = [e for e in execs if e["parte"] == "Exemplo A"]
    if exA:
        L += ["## Exemplo A – Semana do Cliente", ""]
        eps = ["GET /api/cardapio", "POST /api/pedidos", "GET /api/pedidos/[id]", "GET /api/relatorio/vendas"]
        L += ["| Execução | Usuários (máx.) | Req. | req/s | p95 geral | " + " | ".join(f"p95 {n}" for n in eps)
              + " | % falhas | Decisão |", "|" + "---|" * (6 + len(eps) + 1)]
        for e in exA:
            L.append(f"| {e['nome']} (nosso) | {e['usuarios_max']} | {e['requisicoes']} | {f1(e['req_s'])} | {f0(e['p95'])} | "
                     + " | ".join(f0(e["endpoints"].get(n, {}).get("p95")) for n in eps)
                     + f" | {f2(e['falhas_pct'])} | {e['decisao']} |")
        for nome, r in (ref_kit or {}).items():
            if nome == "pico":
                continue
            ag = r["Aggregated"]
            L.append(f"| {nome}.html (kit do professor) | – | {ag['num_requests']} | {f1(ag['total_rps'])} | "
                     f"{f0(ag['p95'])} | " + " | ".join(f0(r.get(n, {}).get("p95")) for n in eps)
                     + f" | {f2(100 * ag['num_failures'] / max(ag['num_requests'], 1))} | – |")
        est = next((e for e in exA if e["tipo"] == "estresse"), None)
        if est:
            L += ["", "p95 da janela de 10 s no fim de cada degrau do estresse (nosso `exemplo_estresse_stats_history.csv`):", "",
                  "| Usuários | " + " | ".join(eps) + " | Agregado |", "|" + "---|" * (len(eps) + 2)]
            for u, v in p95_por_degrau(est, set(eps) | {"Aggregated"}).items():
                if u:
                    L.append(f"| {u} | " + " | ".join(f0(v.get(n)) for n in eps) + f" | {f0(v.get('Aggregated'))} |")
            deg = degradacao(est, {n: 500 for n in eps} | {"GET /api/relatorio/vendas": 500})
            L += ["", "Primeiro instante (3 s seguidos) com p95 de janela > 500 ms, por endpoint, no estresse:", ""]
            for n, d in deg.items():
                L.append(f"- {n}: " + ("não passou de 500 ms" if not d else
                                      f"t = {d['t_s']} s, {d['usuarios']} usuários (p95 janela {f0(d['p95_janela'])} ms)"))
        L.append("")

    # ---------------- Desafio A
    dA = [e for e in execs if e["parte"] == "Desafio A"]
    if dA:
        eps = ["GET /api/disciplinas", "POST /api/matriculas", "GET /api/matriculas/[id]/comprovante"]

        def soma(chave):
            return lambda g: media_faixa([e["integridade"].get(chave) for e in g])

        L += ["## Desafio A – Abertura da matrícula", "",
              "Metas: p95 geral ≤ 800 ms; p95 comprovante ≤ 1500 ms; erros técnicos < 1 %; nunca vagas negativas. "
              "409/422 = regra de negócio (sucesso no Locust), contadas à parte.", ""]
        L += tabela_patamares(execs, "Desafio A", eps, [("201", soma("total_201")), ("409", soma("total_409")),
                                                         ("422", soma("total_422"))])
        L += ["", "### Por execução: metas, respostas de negócio e integridade", "",
              "| Execução | Usuários | p95 geral | p95 comprovante | erros técnicos % | 201 | 409 vagas | 409 já matric. "
              "| 422 | Vagas negativas? | Vagas consumidas = 201? | Interrompida |", "|" + "---|" * 12]
        for e in dA:
            i = e["integridade"]
            r = i.get("respostas", {})
            ig = i.get("integridade", {})
            L.append(f"| {e['nome']} | {e['usuarios_max']} | {f0(e['p95'])} | "
                     f"{f0(e['endpoints'].get(eps[2], {}).get('p95'))} | {f2(e['falhas_pct'])} | {r.get('201', 0)} | "
                     f"{r.get('409_vagas_esgotadas', 0)} | {r.get('409_aluno_ja_matriculado', 0)} | {i.get('total_422', 0)} | "
                     f"{'SIM ' + str(ig.get('disciplinas_com_vagas_negativas')) if ig.get('disciplinas_com_vagas_negativas') else 'não'} | "
                     f"{'sim' if ig and not ig.get('divergencias') else ('NÃO ' + str(ig.get('divergencias')) if ig else '?')} | "
                     f"{interrupcao_txt(e)} |")
        L += ["", "### Qual endpoint piora primeiro (p95 da janela de 10 s acima do limite por 3 s seguidos)", "",
              "Limites: oferta e matrícula 800 ms (meta geral), comprovante 1500 ms.", "",
              "| Execução | " + " | ".join(eps) + " |", "|" + "---|" * (len(eps) + 1)]
        for e in dA:
            deg = degradacao(e, LIMITE_ENDPOINT_DESAFIO_A)
            L.append(f"| {e['nome']} | " + " | ".join(
                "não passou" if not deg[n] else f"t={deg[n]['t_s']} s, {deg[n]['usuarios']} u ({f0(deg[n]['p95_janela'])} ms)"
                for n in eps) + " |")
        picos = [x for x in dA if x["tipo"] == "pico_completo"]
        if picos:
            L += ["", "### Recuperação do pico completo (depois da descida de 200 para 20 alunos)", "",
                  "Janela de 10 s; t contado a partir da descida. Metas: p95 geral ≤ 800 ms, p95 comprovante ≤ 1500 ms, "
                  "erros técnicos < 1 %.", "",
                  "| Execução | Descida em t (s) | Duração da fase com 20 u (s) | 1ª janela após a descida: p95 geral / comprovante / % erros "
                  "| Último instante com comprovante > 1500 ms (s) | Dentro das metas desde (s) | Última janela: p95 geral / comprovante / % erros |",
                  "|---|---|---|---|---|---|---|"]
            for e in picos:
                r = recuperacao_pico(e)
                if not r or not r["primeira"]:
                    continue
                p, u = r["primeira"], r["ultima"]
                L.append(f"| {e['nome']} | {r['descida_em_t_s']} | {r['fase_20u_s']} | {f0(p[1])} / {f0(p[2])} / {p[3]:.2f} % "
                         f"| {r['ultimo_comprovante_acima_meta_s'] if r['ultimo_comprovante_acima_meta_s'] is not None else '–'} "
                         f"| {r['dentro_da_meta_desde_s'] if r['dentro_da_meta_desde_s'] is not None else 'não voltou'} "
                         f"| {f0(u[1])} / {f0(u[2])} / {u[3]:.2f} % |")
        com_rec = [x for x in dA if x.get("recursos")]
        if com_rec:
            L += ["", "### Recursos da máquina durante as execuções refeitas (psutil, 1 amostra/s)", "",
                  "CPU do servidor em % da máquina inteira (12 processadores lógicos). A CPU do processo do Locust não foi "
                  "medida nestas execuções: o python.exe do .venv é um lançador que cria o Python real como processo filho "
                  "depois que o monitor começou, e o monitor só olhava a árvore inicial (corrigido depois em executar_bateria.py; "
                  "a CPU da máquina inteira já inclui o Locust).", "",
                  "| Execução | Amostras | CPU máquina pico / média (%) | Memória pico (% / GB) | CPU servidor pico (%) |",
                  "|---|---|---|---|---|"]
            for e in com_rec:
                r = e["recursos"]
                L.append(f"| {e['nome']} | {r['amostras']} | {r['cpu_maquina_pico_pct']} / {r['cpu_maquina_media_pct']} | "
                         f"{r['memoria_pico_pct']} / {r['memoria_pico_gb']} | {r['cpu_servidor_pico_pct']} |")
        for e in [x for x in dA if x["tipo"] == "estresse"]:
            L += ["", f"p95 da janela de 10 s no fim de cada degrau – {e['nome']}:", "",
                  "| Usuários | " + " | ".join(eps) + " | Agregado |", "|" + "---|" * (len(eps) + 2)]
            for u, v in p95_por_degrau(e, set(eps) | {"Aggregated"}).items():
                if u:
                    L.append(f"| {u} | " + " | ".join(f0(v.get(n)) for n in eps) + f" | {f0(v.get('Aggregated'))} |")
        L.append("")

    # ---------------- Exemplo B
    exB = [e for e in execs if e["parte"] == "Exemplo B"]
    if exB:
        L += ["## Exemplo B – Catálogo", "", "| Execução | Usuários | Req. | req/s | p50 | p95 | p99 | % falhas | 503 | Decisão |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for e in exB:
            L.append(f"| {e['nome']} | {e['usuarios_max']} | {e['requisicoes']} | {f1(e['req_s'])} | {f0(e['p50'])} | "
                     f"{f0(e['p95'])} | {f0(e['p99'])} | {f2(e['falhas_pct'])} | {e['n503']} | {e['decisao']} |")
        L.append("")

    # ---------------- Desafio B
    dB = [e for e in execs if e["parte"] == "Desafio B"]
    if dB:
        L += ["## Desafio B – Consulta de minicursos", "", "Metas: p95 ≤ 500 ms e falhas ≤ 1 % (com 20 usuários).", ""]
        L += tabela_patamares(execs, "Desafio B", ["GET /api/cursos", "GET /api/cursos/1"],
                              [("503 (média)", lambda g: media_faixa([e["n503"] for e in g]))])
        L += ["", "### Recuperação (janela de 10 s do `_stats_history.csv` da fase de recuperação)", "",
              "| Execução | Início após estresse 2 (s) | 1ª janela: p95 / % falhas | Dentro da meta desde (s) | Pior janela p95 / % falhas | Voltou em ≤ 30 s? |",
              "|---|---|---|---|---|---|"]
        for e in [x for x in dB if x["tipo"] == "recuperacao20"]:
            r = recuperacao(e, 500, 1.0, 30)
            gap = intervalo_apos(execs, e, e["nome"].replace("recuperacao20", "estresse100"))
            if r:
                L.append(f"| {e['nome']} | {f0(gap)} | {f0(r['primeira_janela']['p95'])} ms / {r['primeira_janela']['falhas_pct']} % "
                         f"(t={r['primeira_janela']['t_s']} s) | {r['dentro_da_meta_desde_s']} | {f0(r['pior_p95_janela'])} ms / "
                         f"{r['pior_falhas_janela_pct']} % | {'sim' if r['recuperou'] else 'não'} |")
        L.append("")

    # ---------------- Projeto anterior
    pA = [e for e in execs if e["parte"] == "Projeto anterior"]
    if pA:
        eps = ["GET /laboratorios/", "POST /reservas/", "GET /reservas/[id]"]
        L += ["## Projeto anterior – Reserva de Laboratórios", "",
              "Metas próprias (30 u): p95 listagem ≤ 300 ms, p95 reserva ≤ 800 ms, p95 geral ≤ 500 ms, falhas ≤ 0,5 %, "
              "nenhuma reserva perdida.", ""]
        L += tabela_patamares(execs, "Projeto anterior", eps, [
            ("Reservas 201", lambda g: media_faixa([e["integridade"].get("reservas_confirmadas_201") for e in g])),
            ("Perdidas", lambda g: media_faixa([e["integridade"].get("reservas_perdidas") for e in g])),
            ("Reservas no JSON ao fim", lambda g: media_faixa([e["integridade"].get("reservas_no_arquivo_fim") for e in g]))])
        L += ["", "### Recuperação (30 u logo após o estresse 2, mesmo servidor e mesmo arquivo JSON)", "",
              "| Execução | Início após estresse 2 (s) | Reservas no JSON no início | 1ª janela: p95 / % falhas | Dentro da meta desde (s) | Pior janela p95 / % falhas | Voltou em ≤ 60 s? |",
              "|---|---|---|---|---|---|---|"]
        for e in [x for x in pA if x["tipo"] == "recuperacao30"]:
            r = recuperacao(e, 500, 0.5, 60)
            gap = intervalo_apos(execs, e, e["nome"].replace("recuperacao30", "estresse120"))
            if r:
                L.append(f"| {e['nome']} | {f0(gap)} | {e['integridade'].get('reservas_no_arquivo_inicio')} | "
                         f"{f0(r['primeira_janela']['p95'])} ms / {r['primeira_janela']['falhas_pct']} % | "
                         f"{r['dentro_da_meta_desde_s']} | {f0(r['pior_p95_janela'])} ms / {r['pior_falhas_janela_pct']} % | "
                         f"{'sim' if r['recuperou'] else 'não'} |")
        L += ["", "### Falhas registradas (todas as execuções do projeto anterior)", ""]
        tot = defaultdict(int)
        for e in pA:
            for n, err, k in e["falhas_lista"]:
                tot[(n, err[:110])] += k
        L += [f"- {k}x `{n}`: {err}" for (n, err), k in sorted(tot.items(), key=lambda x: -x[1])] or ["- nenhuma"]
        L.append("")

    (RES / "tabelas_resumo.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------- referência do kit
def extrair_referencia_kit(kit):
    pasta = Path(kit) / "02_Pacote_A_SaborExpress_Matricula/trabalho1-desempenho/solucao-professor/python/resultados-exemplo"
    ref = {}
    for nome in ("carga", "estresse", "pico"):
        html = (pasta / f"{nome}.html").read_text(encoding="utf-8")
        m = re.search(r"window\.templateArgs = (\{.*?\});?\s*\n", html, re.S)
        args = json.loads(m.group(1))
        ref[nome] = {s["name"]: {"num_requests": s["num_requests"], "num_failures": s["num_failures"],
                                 "p95": s["response_time_percentile_0.95"], "p99": s["response_time_percentile_0.99"],
                                 "median": s["median_response_time"], "total_rps": s["total_rps"]}
                     for s in args["requests_statistics"]}
        ref[nome]["_periodo"] = {"inicio": args.get("start_time"), "fim": args.get("end_time"),
                                 "duracao": args.get("duration")}
    destino = RES / "pacote-A" / "referencia_kit.json"
    destino.write_text(json.dumps(ref, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"referência do kit salva em {destino}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit")
    a = ap.parse_args()
    if a.kit:
        extrair_referencia_kit(a.kit)
    ref = ler_json(RES / "pacote-A" / "referencia_kit.json")
    ref = {k: {n: v for n, v in d.items() if not n.startswith("_")} for k, d in ref.items()}
    execs = carregar_execucoes()
    escrever_registro_md(execs)
    escrever_registro_csv(execs)
    escrever_tabelas(execs, ref)
    print(f"{len(execs)} execuções consolidadas")


if __name__ == "__main__":
    main()
