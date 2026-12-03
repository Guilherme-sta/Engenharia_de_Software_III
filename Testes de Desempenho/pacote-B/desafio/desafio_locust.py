"""Novo desafio: complete as tarefas e as verificações conforme o roteiro.
Mistura exigida: 70% de listagem e 30% de detalhe em expectativa.
O peso define probabilidade, não uma proporção exata por execução.

DESAFIO B - Trabalho 1: consulta de minicursos (completado pela equipe)

  GET /api/cursos    peso 7 -> HTTP 200, total = 3, 3 itens e o curso esperado "Python" (id 1)
                                presente, além de "Java" e "Testes de Software".
  GET /api/cursos/1  peso 3 -> HTTP 200, id = 1, nome = "Python" e vagas = 2.
  Pausa de 0,2 a 0,6 s (mesma do exemplo resolvido), timeout de 5 s.
  503 ("Capacidade didática ocupada") é registrado como falha: é a evidência de
  sobrecarga que o servidor dá de propósito acima de 4 consultas simultâneas.

Executar (servidor: python app.py, na pasta pacote-B):
  python -m locust -f desafio/desafio_locust.py --host http://127.0.0.1:8000 --headless `
      -u 20 -r 2 -t 90s --stop-timeout 5s --csv-full-history `
      --csv ..\\resultados\\pacote-B\\desafio_carga20_r1 --html ..\\resultados\\pacote-B\\desafio_carga20_r1.html
"""
import sys
from pathlib import Path

from locust import HttpUser, between, task

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comum"))
import criterio_parada  # noqa: E402,F401  (registra o critério de interrupção do guia)

CURSOS_ESPERADOS = {1: "Python", 2: "Java", 3: "Testes de Software"}


class Visitante(HttpUser):
    wait_time = between(0.2, 0.6)

    @task(7)
    def listar_cursos(self):
        with self.client.get("/api/cursos", name="GET /api/cursos",
                             catch_response=True, timeout=5) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
                return
            try:
                d = r.json()
                itens = {c["id"]: c["nome"] for c in d["itens"]}
            except (ValueError, KeyError, TypeError):
                r.failure("resposta inválida")
                return
            if d.get("total") != 3 or len(itens) != 3:
                r.failure(f"total = {d.get('total')} (esperado 3)")
            elif itens.get(1) != "Python":
                r.failure("curso esperado 'Python' (id 1) ausente")
            elif itens != CURSOS_ESPERADOS:
                r.failure(f"cursos inesperados: {itens}")

    @task(3)
    def detalhar_curso(self):
        with self.client.get("/api/cursos/1", name="GET /api/cursos/1",
                             catch_response=True, timeout=5) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
                return
            try:
                d = r.json()
                ok = d["id"] == 1 and d["nome"] == "Python" and d["vagas"] == 2
            except (ValueError, KeyError, TypeError):
                r.failure("resposta inválida")
                return
            if not ok:
                r.failure(f"detalhe inesperado: {d}")
