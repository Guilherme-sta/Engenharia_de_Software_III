"""
Critério de interrupção do Guia do Aluno (Trabalho 1), aplicado automaticamente pelo Locust.

    "Interromper se a máquina ficar instável, se as falhas passarem de 20% por 10 s
     ou se o p95 passar de 2000 ms por 10 s."

Como funciona
  - Um greenlet verifica, a cada 1 s, a janela móvel dos últimos 10 s do agregado:
      * p95 da janela  -> stats.total.get_current_response_time_percentile(0.95)
        (a mesma janela de 10 s que o Locust usa no gráfico e no _stats_history.csv);
      * % de falhas da janela -> soma de num_fail_per_sec / num_reqs_per_sec nos
        últimos 10 s completos.
  - Se a MESMA condição (falhas > 20% ou p95 > 2000 ms) ficar verdadeira em 10
    verificações seguidas (10 s), o teste é encerrado com runner.quit() e o motivo
    é registrado no console e em <prefixo do --csv>_criterio.json.
  - A instabilidade da máquina não é medida aqui: ela é observada pela equipe e
    anotada no registro das execuções.

Uso
  - Os scripts escritos pela equipe importam este módulo (basta o import).
  - Para os exemplos do professor, que não podem ser alterados, ele é carregado como
    segundo arquivo:  locust -f locustfile.py,../../comum/criterio_parada.py ...
  - CRITERIO_PARADA=0 desliga a interrupção (só registra), para estudo.
"""
import json
import logging
import os
import time

import gevent
from locust import events
from locust.runners import LocalRunner, MasterRunner

LIMITE_FALHAS = 0.20       # 20 %
LIMITE_P95_MS = 2000       # ms
JANELA_S = 10              # segundos seguidos com a condição verdadeira
MIN_REQ_JANELA = 20        # evita decidir com pouquíssimas amostras

log = logging.getLogger("criterio_parada")

ESTADO = {
    "criterio": f"falhas > {LIMITE_FALHAS:.0%} por {JANELA_S} s ou p95 > {LIMITE_P95_MS} ms por {JANELA_S} s",
    "ativo": os.getenv("CRITERIO_PARADA", "1") != "0",   # CRITERIO_PARADA=0 -> só registra
    "condicao_atingida": False,    # a condição de parada ocorreu (interrompendo ou não)
    "interrompido": False,         # o teste foi de fato encerrado pelo critério
    "motivo": None,
    "tempo_decorrido_s": None,
    "usuarios_no_momento": None,
    "pior_p95_janela_ms": 0,
    "pior_falhas_janela_pct": 0.0,
    "segundos_com_p95_acima": 0,
    "segundos_com_falhas_acima": 0,
}


def _janela_falhas(total, agora):
    segundos = range(agora - JANELA_S, agora)
    req = sum(total.num_reqs_per_sec.get(s, 0) for s in segundos)
    fal = sum(total.num_fail_per_sec.get(s, 0) for s in segundos)
    return req, fal


def _monitor(environment):
    runner = environment.runner
    seguidos_p95 = 0
    seguidos_falhas = 0
    inicio = None
    ativo = ESTADO["ativo"]
    while True:
        gevent.sleep(1)
        if runner.state not in ("spawning", "running"):
            seguidos_p95 = seguidos_falhas = 0
            continue
        if inicio is None:
            inicio = time.time()
        total = environment.stats.total
        agora = int(time.time())
        req, fal = _janela_falhas(total, agora)
        if req < MIN_REQ_JANELA:
            continue
        p95 = total.get_current_response_time_percentile(0.95) or 0
        taxa = fal / req if req else 0.0
        ESTADO["pior_p95_janela_ms"] = max(ESTADO["pior_p95_janela_ms"], int(p95))
        ESTADO["pior_falhas_janela_pct"] = round(max(ESTADO["pior_falhas_janela_pct"], taxa * 100), 2)
        seguidos_p95 = seguidos_p95 + 1 if p95 > LIMITE_P95_MS else 0
        seguidos_falhas = seguidos_falhas + 1 if taxa > LIMITE_FALHAS else 0
        ESTADO["segundos_com_p95_acima"] += 1 if p95 > LIMITE_P95_MS else 0
        ESTADO["segundos_com_falhas_acima"] += 1 if taxa > LIMITE_FALHAS else 0
        motivo = None
        if seguidos_falhas >= JANELA_S:
            motivo = f"falhas na janela de 10 s = {taxa:.1%} (> {LIMITE_FALHAS:.0%}) por {JANELA_S} s seguidos"
        elif seguidos_p95 >= JANELA_S:
            motivo = f"p95 na janela de 10 s = {p95:.0f} ms (> {LIMITE_P95_MS} ms) por {JANELA_S} s seguidos"
        if motivo and not ESTADO["condicao_atingida"]:     # registra só a 1ª ocorrência
            ESTADO.update(
                condicao_atingida=True,
                interrompido=ativo,
                motivo=motivo if ativo else f"(apenas registrado, CRITERIO_PARADA=0) {motivo}",
                tempo_decorrido_s=round(time.time() - inicio, 1),
                usuarios_no_momento=runner.user_count,
            )
            log.warning("[CRITÉRIO DE PARADA] %s | usuários = %s | t = %.0f s",
                        motivo, runner.user_count, time.time() - inicio)
            if ativo:
                runner.quit()
                return


@events.init.add_listener
def _ao_iniciar(environment, **_):
    if isinstance(environment.runner, (LocalRunner, MasterRunner)):
        gevent.spawn(_monitor, environment)


@events.quitting.add_listener
def _ao_sair(environment, **_):
    opcoes = environment.parsed_options
    prefixo = getattr(opcoes, "csv_prefix", None) if opcoes else None
    if ESTADO["interrompido"]:
        print(f"\n[CRITÉRIO DE PARADA] teste INTERROMPIDO: {ESTADO['motivo']} "
              f"(t = {ESTADO['tempo_decorrido_s']} s, usuários = {ESTADO['usuarios_no_momento']})")
    elif ESTADO["condicao_atingida"]:
        print(f"\n[CRITÉRIO DE PARADA] DESLIGADO (CRITERIO_PARADA=0): a condição foi atingida em "
              f"t = {ESTADO['tempo_decorrido_s']} s com {ESTADO['usuarios_no_momento']} usuários, mas o teste seguiu "
              f"até o fim (pior p95 de janela = {ESTADO['pior_p95_janela_ms']} ms)")
    else:
        print(f"\n[CRITÉRIO DE PARADA] não acionado (pior p95 de janela = {ESTADO['pior_p95_janela_ms']} ms, "
              f"pior % de falhas de janela = {ESTADO['pior_falhas_janela_pct']} %)")
    if prefixo:
        with open(f"{prefixo}_criterio.json", "w", encoding="utf-8") as f:
            json.dump(ESTADO, f, ensure_ascii=False, indent=2)
