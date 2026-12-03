"""
DESAFIO A - Trabalho 1: abertura da matrícula 2026.2 (Locust / Python)

Cenário: às 19h a coordenação libera a matrícula e os 200 alunos entram no portal quase juntos.

Jornadas do aluno (pesos nominais; ver justificativa no plano_de_desempenho.md):
  consultar a oferta ............ GET  /api/disciplinas                    peso 6 (60 %)
  matricular .................... POST /api/matriculas                     peso 2 (20 %)
  baixar o comprovante .......... GET  /api/matriculas/<id>/comprovante    peso 2 (20 %)
  - Quem ainda não tem matrícula e tenta "baixar o comprovante" volta para a oferta;
    quem já se matriculou (ou desistiu) e cairia em "matricular" também volta para a
    oferta. Assim cada aluno faz no máximo uma matrícula com sucesso, como no mundo real.

Massa de dados:
  - Um aluno diferente por usuário virtual: 20260001 ... 20260200 (faixa válida do app.py:
    ALUNOS = 2026 + 0001..0200). Nunca se repete dentro da execução.
  - Do 201º usuário virtual em diante (só no estresse, que vai até 400) não existem mais
    alunos válidos: esses usuários representam acessos extras à página de oferta
    (calouros, outras abas, visitantes) e fazem SÓ GET /api/disciplinas.
  - Combinações de 2 a 4 disciplinas SEM choque de horário, sorteadas com semente = número
    do aluno (reprodutível). Horários lidos no app.py: ES3 e RED são SEG-19h (choque);
    BD2 TER-19h; PW2 QUA-19h; IHC QUI-19h; EMP SEX-19h; MOB QUA-21h.
  - Se a resposta for 409 por vagas esgotadas, o aluno retira as disciplinas esgotadas e
    tenta outra combinação; se não sobrar disciplina, desiste (só consulta).

Verificações (status E conteúdo):
  GET  /api/disciplinas  -> 200, lista com as 7 disciplinas, nenhuma vaga negativa.
  POST /api/matriculas   -> 201 = sucesso (id, comprovante COMP-NNNNNN, mesmas disciplinas,
                            mesmo aluno). 409 e 422 = regra de negócio: resp.success() e
                            contagem à parte, por tipo. Qualquer outro status, 5xx ou
                            timeout = falha técnica.
  GET  comprovante       -> 200, número COMP-NNNNNN, id, aluno e disciplinas da matrícula.

Perfis (variável TIPO_TESTE, LoadTestShape):
  carga    : 100 alunos (10/s) mantidos até 120 s.
  pico     : 0 -> 200 alunos em 10 s (20/s), 200 mantidos até 40 s, queda para 20 alunos
             e observação até 90 s.
  estresse : degraus de +50 alunos a cada 30 s (50, 100, ..., 400) ou até o critério de
             interrupção do guia (módulo comum/criterio_parada.py).

Ao final (test_stop) consulta GET /api/disciplinas e grava <prefixo>_integridade.json:
vagas negativas, vagas consumidas x 201 recebidos e o total de 201, 409 e 422.

Executar (sistema em outro terminal; zerar antes: POST /api/admin/reset):
  $env:TIPO_TESTE="carga"; python -m locust -f locustfile_matricula.py --host http://127.0.0.1:5000 `
      --headless --stop-timeout 15s --csv-full-history `
      --csv ..\\..\\resultados\\pacote-A\\desafio_carga_r1 --html ..\\..\\resultados\\pacote-A\\desafio_carga_r1.html
"""
import itertools
import json
import os
import random
import re
import sys
from collections import Counter
from pathlib import Path

import requests
from locust import HttpUser, LoadTestShape, between, events, task

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comum"))
import criterio_parada  # noqa: E402,F401  (registra o critério de interrupção do guia)

# ---------------------------------------------------------------------------
# Dados lidos do app.py (DISCIPLINAS_BASE e ALUNOS)
# ---------------------------------------------------------------------------
HORARIOS = {
    "ES3": "SEG-19h", "BD2": "TER-19h", "PW2": "QUA-19h", "RED": "SEG-19h",
    "IHC": "QUI-19h", "EMP": "SEX-19h", "MOB": "QUA-21h",
}
VAGAS_INICIAIS = {"ES3": 40, "BD2": 40, "PW2": 35, "RED": 30, "IHC": 30, "EMP": 50, "MOB": 5}
TOTAL_ALUNOS = 200
RE_COMPROVANTE = re.compile(r"^COMP-\d{6}$")
TIMEOUT_S = 10

# Metas da coordenação (guia)
META_P95_GERAL_MS = 800
META_P95_COMPROVANTE_MS = 1500
META_ERRO_TECNICO = 0.01

NOME_OFERTA = "GET /api/disciplinas"
NOME_MATRICULA = "POST /api/matriculas"
NOME_COMPROVANTE = "GET /api/matriculas/[id]/comprovante"

_seq_usuario = itertools.count(1)
CONTAGEM = Counter()          # 201, 409 por motivo, 422 por motivo, outros
VAGAS_CONSUMIDAS = Counter()  # por disciplina, somando só as respostas 201


def escolher_combinacao(rng, esgotadas):
    """2 a 4 disciplinas, no máximo uma por horário (sem choque), fora das esgotadas."""
    por_horario = {}
    for cod, hor in HORARIOS.items():
        if cod not in esgotadas:
            por_horario.setdefault(hor, []).append(cod)
    if not por_horario:
        return None
    horarios = sorted(por_horario)
    k = min(len(horarios), rng.randint(2, 4))
    escolhidas = [rng.choice(por_horario[h]) for h in rng.sample(horarios, k)]
    assert len({HORARIOS[c] for c in escolhidas}) == len(escolhidas), "combinação com choque"
    return sorted(escolhidas)


class Aluno(HttpUser):
    wait_time = between(1, 4)

    def on_start(self):
        self.numero = next(_seq_usuario)
        self.matricula = f"2026{self.numero:04d}" if self.numero <= TOTAL_ALUNOS else None
        self.rng = random.Random(self.numero)
        self.esgotadas = set()
        self.disciplinas = escolher_combinacao(self.rng, self.esgotadas) if self.matricula else None
        self.id_matricula = None
        self.desistiu = False
        CONTAGEM["usuarios_virtuais"] += 1
        CONTAGEM["usuarios_com_aluno" if self.matricula else "usuarios_so_consulta"] += 1

    # ------------------------------------------------------------------ oferta
    @task(6)
    def consultar_oferta(self):
        with self.client.get("/api/disciplinas", name=NOME_OFERTA, catch_response=True,
                             timeout=TIMEOUT_S) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
                return
            try:
                lista = r.json()
                codigos = {d["codigo"] for d in lista}
                negativas = [d["codigo"] for d in lista if int(d["vagas"]) < 0]
            except (ValueError, KeyError, TypeError):
                r.failure("resposta inválida (não é a lista de disciplinas)")
                return
            if codigos != set(HORARIOS):
                r.failure(f"oferta incompleta: {sorted(codigos)}")
            elif negativas:
                CONTAGEM["leituras_com_vaga_negativa"] += 1
                r.failure(f"VAGAS NEGATIVAS em {negativas}")
            else:
                # o aluno aprende quais disciplinas já esgotaram
                self.esgotadas |= {d["codigo"] for d in lista if d["vagas"] == 0}

    # --------------------------------------------------------------- matrícula
    @task(2)
    def matricular(self):
        if not self.matricula or self.id_matricula or self.desistiu:
            return self.consultar_oferta()
        if self.disciplinas is None or set(self.disciplinas) & self.esgotadas:
            self.disciplinas = escolher_combinacao(self.rng, self.esgotadas)
        if not self.disciplinas:
            self.desistiu = True
            CONTAGEM["alunos_que_desistiram"] += 1
            return self.consultar_oferta()
        corpo = {"aluno": self.matricula, "disciplinas": self.disciplinas}
        with self.client.post("/api/matriculas", json=corpo, name=NOME_MATRICULA,
                              catch_response=True, timeout=TIMEOUT_S) as r:
            if r.status_code == 201:
                try:
                    d = r.json()
                    ok = (isinstance(d["id"], int) and RE_COMPROVANTE.match(d["comprovante"])
                          and d["aluno"] == self.matricula and d["disciplinas"] == self.disciplinas)
                except (ValueError, KeyError, TypeError):
                    ok = False
                if not ok:
                    r.failure("201 com conteúdo inesperado")
                    return
                self.id_matricula = d["id"]
                CONTAGEM["201"] += 1
                VAGAS_CONSUMIDAS.update(self.disciplinas)
                r.success()
            elif r.status_code in (409, 422):
                erro = self._erro(r)
                if r.status_code == 409 and erro.startswith("Vagas esgotadas"):
                    CONTAGEM["409_vagas_esgotadas"] += 1
                    self.esgotadas |= set(re.findall(r"[A-Z0-9]{3}", erro.split(":", 1)[-1]))
                    self.disciplinas = None
                elif r.status_code == 409 and "já possui matrícula" in erro:
                    CONTAGEM["409_aluno_ja_matriculado"] += 1
                    self.desistiu = True
                elif r.status_code == 409:
                    CONTAGEM["409_outro"] += 1
                else:
                    CONTAGEM["422_" + erro[:40]] += 1
                    self.disciplinas = None
                r.success()  # regra de negócio correta: não é erro técnico
            else:
                CONTAGEM[f"falha_tecnica_matricula_{r.status_code}"] += 1
                r.failure(f"HTTP {r.status_code}")

    # ------------------------------------------------------------- comprovante
    @task(2)
    def baixar_comprovante(self):
        if not self.id_matricula:
            return self.consultar_oferta()
        with self.client.get(f"/api/matriculas/{self.id_matricula}/comprovante",
                             name=NOME_COMPROVANTE, catch_response=True, timeout=TIMEOUT_S) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
                return
            try:
                d = r.json()
                ok = (RE_COMPROVANTE.match(d["comprovante"]) and d["id"] == self.id_matricula
                      and d["aluno"] == self.matricula and d["disciplinas"] == self.disciplinas)
            except (ValueError, KeyError, TypeError):
                ok = False
            if not ok:
                r.failure("comprovante sem número COMP- ou com dados de outra matrícula")

    @staticmethod
    def _erro(r):
        try:
            return str(r.json().get("erro", ""))
        except ValueError:
            return ""


class Perfil(LoadTestShape):
    """Curva de usuários conforme TIPO_TESTE (carga, pico, estresse)."""
    tipo = os.getenv("TIPO_TESTE", "carga")

    def tick(self):
        t = self.get_run_time()
        if self.tipo == "carga":
            return (100, 10) if t < 120 else None
        if self.tipo == "pico":
            if t < 40:
                return (200, 20)        # 0 -> 200 em 10 s e mantém até 40 s
            if t < 90:
                return (20, 50)         # desce para 20 e observa a volta
            return None
        if self.tipo == "estresse":
            usuarios = 50 * (int(t // 30) + 1)   # 50, 100, ..., 400
            return (usuarios, 25) if usuarios <= 400 else None
        raise ValueError(f"TIPO_TESTE desconhecido: {self.tipo}")


# ---------------------------------------------------------------------------
# Integridade das vagas e avaliação das metas ao final de cada execução
# ---------------------------------------------------------------------------
RESUMO = {}


@events.test_stop.add_listener
def verificar_integridade(environment, **_):
    try:
        lista = requests.get(f"{environment.host}/api/disciplinas", timeout=30).json()
    except (requests.RequestException, ValueError) as e:
        RESUMO["integridade"] = {"erro_ao_consultar": str(e)}
        print(f"[INTEGRIDADE] não foi possível consultar a oferta: {e}")
        return
    vagas = {d["codigo"]: d["vagas"] for d in lista}
    negativas = {c: v for c, v in vagas.items() if v < 0}
    consumidas_servidor = {c: VAGAS_INICIAIS[c] - vagas[c] for c in VAGAS_INICIAIS}
    divergentes = {c: {"servidor": consumidas_servidor[c], "locust_201": VAGAS_CONSUMIDAS[c]}
                   for c in VAGAS_INICIAIS if consumidas_servidor[c] != VAGAS_CONSUMIDAS[c]}
    RESUMO["integridade"] = {
        "vagas_finais": vagas,
        "disciplinas_com_vagas_negativas": negativas,
        "vagas_consumidas_no_servidor": consumidas_servidor,
        "vagas_consumidas_pelas_respostas_201": dict(VAGAS_CONSUMIDAS),
        "divergencias": divergentes,
    }
    print(f"[INTEGRIDADE] vagas finais: {vagas}")
    print("[INTEGRIDADE] " + ("NENHUMA disciplina com vagas negativas" if not negativas
                              else f"VAGAS NEGATIVAS: {negativas}"))
    print("[INTEGRIDADE] vagas consumidas = soma das matrículas 201: "
          + ("SIM" if not divergentes else f"NÃO {divergentes}"))


@events.quitting.add_listener
def avaliar_metas(environment, **_):
    stats = environment.stats
    total = stats.total
    contagem = dict(sorted(CONTAGEM.items()))
    n409 = sum(v for k, v in CONTAGEM.items() if k.startswith("409"))
    n422 = sum(v for k, v in CONTAGEM.items() if k.startswith("422"))
    print(f"\n[RESPOSTAS] 201 = {CONTAGEM['201']} | 409 = {n409} | 422 = {n422} | detalhes: {contagem}")
    metas = {}
    if total.num_requests:
        comp = stats.entries.get((NOME_COMPROVANTE, "GET"))
        p95 = total.get_response_time_percentile(0.95)
        p95_comp = comp.get_response_time_percentile(0.95) if comp and comp.num_requests else None
        metas = {
            "p95_geral_ms": p95, "meta_p95_geral_ms": META_P95_GERAL_MS,
            "p95_comprovante_ms": p95_comp, "meta_p95_comprovante_ms": META_P95_COMPROVANTE_MS,
            "erro_tecnico": total.fail_ratio, "meta_erro_tecnico": META_ERRO_TECNICO,
        }
        metas["atendeu"] = bool(p95 <= META_P95_GERAL_MS and total.fail_ratio < META_ERRO_TECNICO
                                and (p95_comp is None or p95_comp <= META_P95_COMPROVANTE_MS))
        print(f"[METAS] p95 geral = {p95:.0f} ms (meta {META_P95_GERAL_MS}) | p95 comprovante = "
              f"{p95_comp if p95_comp is None else round(p95_comp)} ms (meta {META_P95_COMPROVANTE_MS}) | "
              f"erros técnicos = {total.fail_ratio:.2%} (meta < 1%) -> "
              f"{'ATENDIDAS' if metas['atendeu'] else 'NÃO ATENDIDAS'}")
    prefixo = getattr(environment.parsed_options, "csv_prefix", None) if environment.parsed_options else None
    if prefixo:
        RESUMO.update(tipo_teste=Perfil.tipo, respostas=contagem, total_201=CONTAGEM["201"],
                      total_409=n409, total_422=n422, metas=metas)
        with open(f"{prefixo}_integridade.json", "w", encoding="utf-8") as f:
            json.dump(RESUMO, f, ensure_ascii=False, indent=2)
