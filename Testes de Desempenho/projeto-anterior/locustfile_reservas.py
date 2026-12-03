"""
PROJETO ANTERIOR - Trabalho 1: Sistema de Reserva de Laboratórios (FastAPI + JSON)

Cenário: início do semestre, quando professores e coordenadores consultam os laboratórios
e fazem as reservas das aulas práticas ao mesmo tempo.

Operações (pesos; justificativa no plano_de_desempenho.md):
  listar laboratórios ........ GET  /laboratorios/        peso 6 (60 %)
  solicitar reserva .......... POST /reservas/            peso 3 (30 %)
  acompanhar a reserva ....... GET  /reservas/<id>        peso 1 (10 %)  (só quem já reservou;
                                                          quem não tem reserva lista os labs)

Massa de dados:
  - No início (test_start) a execução cria, pela API, 5 laboratórios "Lab Desempenho N"
    (ou reaproveita os que já existem, caso da recuperação, que roda no mesmo servidor do
    estresse 2).
  - Cada usuário virtual é um solicitante diferente ("Usuario Carga NNN") e usa o seu
    laboratório (NNN mod 5) em DATAS FUTURAS PRÓPRIAS: o usuário NNN reserva a partir de
    hoje + 1 + (NNN // 5) * 50 dias, um horário de 1 h por pedido (07:00 a 21:00, 14 por dia).
    Nenhuma dupla (laboratório, data, horário) se repete na execução, então não há conflito.

Verificações (status E conteúdo):
  GET  /laboratorios/   -> 200, lista JSON com id/nome/capacidade/status e contendo os 5
                           laboratórios da carga.
  POST /reservas/       -> 201, id preenchido, status "pendente" e os mesmos laboratório,
                           solicitante, data e horários enviados. Qualquer outro status
                           (inclusive 422) é falha: os dados gerados são sempre válidos.
  GET  /reservas/<id>   -> 200 e a mesma reserva. 404 de uma reserva que recebeu 201 é
                           falha de integridade ("reserva perdida").

Ao final (test_stop) consulta GET /reservas/ e grava <prefixo>_integridade.json com o
número de reservas confirmadas (201) x gravadas no arquivo JSON.

Executar (servidor: .\\subir_servidor.ps1 em outro terminal, porta 8001):
  python -m locust -f locustfile_reservas.py --host http://127.0.0.1:8001 --headless `
      -u 30 -r 3 -t 90s --stop-timeout 10s --csv-full-history `
      --csv ..\\resultados\\projeto-anterior\\reservas_carga30_r1 --html ..\\resultados\\projeto-anterior\\reservas_carga30_r1.html
"""
import itertools
import json
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import requests
from locust import HttpUser, between, events, task

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "comum"))
import criterio_parada  # noqa: E402,F401  (registra o critério de interrupção do guia)

N_LABS = 5
NOMES_LABS = [f"Lab Desempenho {i}" for i in range(1, N_LABS + 1)]
LAB_IDS = []
TIMEOUT_S = 10
HORAS = [f"{h:02d}:00" for h in range(7, 22)]   # 07:00 ... 21:00 (14 faixas de 1 h)

_seq_usuario = itertools.count(1)
CONTAGEM = Counter()
INICIO = {}


@events.test_start.add_listener
def preparar_laboratorios(environment, **_):
    """Cria (ou reaproveita) os laboratórios da carga, pela API."""
    host = environment.host
    LAB_IDS.clear()
    existentes = {l["nome"]: l["id"] for l in requests.get(f"{host}/laboratorios/", timeout=30).json()}
    for i, nome in enumerate(NOMES_LABS):
        if nome in existentes:
            LAB_IDS.append(existentes[nome])
            continue
        r = requests.post(f"{host}/laboratorios/", json={"nome": nome, "capacidade": 30 + 5 * i}, timeout=30)
        r.raise_for_status()
        LAB_IDS.append(r.json()["id"])
    INICIO["reservas_no_arquivo"] = len(requests.get(f"{host}/reservas/", timeout=60).json())
    INICIO["labs_reaproveitados"] = sum(n in existentes for n in NOMES_LABS)
    print(f"[PREPARAÇÃO] laboratórios: {LAB_IDS} | reservas já no arquivo: {INICIO['reservas_no_arquivo']}")


class Solicitante(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.numero = next(_seq_usuario)
        self.nome = f"Usuario Carga {self.numero:03d}"
        self.lab_id = LAB_IDS[self.numero % N_LABS]
        self.dia_base = date.today() + timedelta(days=1 + (self.numero // N_LABS) * 50)
        self.pedidos = 0
        self.reservas = []   # (id, corpo enviado)

    def _proximo_horario(self):
        dia = self.dia_base + timedelta(days=self.pedidos // (len(HORAS) - 1))
        h = self.pedidos % (len(HORAS) - 1)
        self.pedidos += 1
        return dia.isoformat(), HORAS[h], HORAS[h + 1]

    @task(6)
    def listar_laboratorios(self):
        with self.client.get("/laboratorios/", name="GET /laboratorios/", catch_response=True,
                             timeout=TIMEOUT_S) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
                return
            try:
                labs = r.json()
                ids = {l["id"] for l in labs if l["nome"] and l["capacidade"] > 0 and l["status"]}
            except (ValueError, KeyError, TypeError):
                r.failure("resposta inválida (não é a lista de laboratórios)")
                return
            if not set(LAB_IDS) <= ids:
                r.failure("laboratórios da carga ausentes da listagem")

    @task(3)
    def solicitar_reserva(self):
        data, inicio, fim = self._proximo_horario()
        corpo = {"laboratorio_id": self.lab_id, "solicitante": self.nome,
                 "data": data, "hora_inicio": inicio, "hora_fim": fim}
        with self.client.post("/reservas/", json=corpo, name="POST /reservas/", catch_response=True,
                              timeout=TIMEOUT_S) as r:
            if r.status_code != 201:
                CONTAGEM[f"post_http_{r.status_code}"] += 1
                r.failure(f"HTTP {r.status_code}: {r.text[:120]}")
                return
            try:
                d = r.json()
                ok = (d["id"] and d["status"] == "pendente"
                      and all(d[k] == v for k, v in corpo.items()))
            except (ValueError, KeyError, TypeError):
                ok = False
            if not ok:
                r.failure("201 com conteúdo diferente do enviado")
                return
            CONTAGEM["201"] += 1
            self.reservas.append((d["id"], corpo))

    @task(1)
    def acompanhar_reserva(self):
        if not self.reservas:
            return self.listar_laboratorios()
        rid, corpo = self.reservas[self.pedidos % len(self.reservas)]
        with self.client.get(f"/reservas/{rid}", name="GET /reservas/[id]", catch_response=True,
                             timeout=TIMEOUT_S) as r:
            if r.status_code == 404:
                CONTAGEM["reserva_perdida_404"] += 1
                r.failure("reserva confirmada com 201 não encontrada (perda de gravação)")
                return
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
                return
            try:
                d = r.json()
                ok = d["id"] == rid and d["data"] == corpo["data"] and d["solicitante"] == corpo["solicitante"]
            except (ValueError, KeyError, TypeError):
                ok = False
            if not ok:
                r.failure("reserva devolvida diferente da criada")


RESUMO = {}


@events.test_stop.add_listener
def verificar_integridade(environment, **_):
    try:
        gravadas = requests.get(f"{environment.host}/reservas/", timeout=120).json()
    except (requests.RequestException, ValueError) as e:
        RESUMO["erro_ao_consultar"] = str(e)
        print(f"[INTEGRIDADE] não foi possível consultar as reservas: {e}")
        return
    novas = len(gravadas) - INICIO.get("reservas_no_arquivo", 0)
    RESUMO.update(
        reservas_no_arquivo_inicio=INICIO.get("reservas_no_arquivo"),
        reservas_no_arquivo_fim=len(gravadas),
        reservas_novas_no_arquivo=novas,
        reservas_confirmadas_201=CONTAGEM["201"],
        reservas_perdidas=CONTAGEM["201"] - novas,
        labs_reaproveitados=INICIO.get("labs_reaproveitados"),
    )
    print(f"[INTEGRIDADE] 201 recebidos = {CONTAGEM['201']} | reservas novas no arquivo = {novas} | "
          f"diferença (perdidas) = {CONTAGEM['201'] - novas}")


@events.quitting.add_listener
def salvar_resumo(environment, **_):
    RESUMO["respostas"] = dict(sorted(CONTAGEM.items()))
    print(f"[RESPOSTAS] {RESUMO['respostas']}")
    prefixo = getattr(environment.parsed_options, "csv_prefix", None) if environment.parsed_options else None
    if prefixo:
        with open(f"{prefixo}_integridade.json", "w", encoding="utf-8") as f:
            json.dump(RESUMO, f, ensure_ascii=False, indent=2)
