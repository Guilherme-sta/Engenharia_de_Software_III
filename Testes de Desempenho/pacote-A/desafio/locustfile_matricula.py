"""
DESAFIO A - Trabalho 1: abertura da matrícula 2026.2 (Locust / Python)

Complete este arquivo conforme o Guia do Aluno (seção Trabalho 1 > Desafio A).

Sistema: python ../../../app/app.py   (http://localhost:5000)
Zerar antes de cada execução:  POST http://localhost:5000/api/admin/reset

Executar (exemplo):
    $env:TIPO_TESTE="carga"; locust -f locustfile_matricula.py --host http://localhost:5000 --headless --csv ../resultados/carga --html ../resultados/carga.html
    (Linux/macOS: TIPO_TESTE=carga locust -f ...)

Dicas:
  - Cada usuário virtual deve ser um aluno diferente (20260001 ... 20260200).
  - 409 e 422 são regras de negócio: marque com resp.success() e conte à parte.
  - Verifique que nenhuma disciplina fica com vagas negativas.
  - Use o exemplo resolvido (../../solucao-professor/python/locustfile.py) como modelo de
    LoadTestShape e de verificação de SLA, mas NÃO copie: o cenário é outro.
"""
import os

from locust import HttpUser, LoadTestShape, between, task


class Aluno(HttpUser):
    wait_time = between(1, 4)

    def on_start(self):
        # TODO: atribuir uma matrícula única a este usuário virtual
        self.matricula = None
        self.id_matricula = None

    @task
    def consultar_oferta(self):
        # TODO: GET /api/disciplinas, validar status e conteúdo (vagas >= 0)
        pass

    # TODO: tarefa para POST /api/matriculas (tratar 201, 409, 422 e erros técnicos)
    # TODO: tarefa para GET /api/matriculas/<id>/comprovante


class Perfil(LoadTestShape):
    tipo = os.getenv("TIPO_TESTE", "carga")

    def tick(self):
        # TODO: carga (100 alunos, 2 min), pico (0 -> 200 em até 10 s), estresse (degraus até 400)
        return None
