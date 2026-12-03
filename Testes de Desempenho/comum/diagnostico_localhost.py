"""
Diagnóstico: por que o Pacote A é testado em http://127.0.0.1:5000 e não em http://localhost:5000.

No Windows, "localhost" resolve primeiro para o IPv6 ::1. O servidor Flask do Pacote A escuta
só em IPv4 (host="0.0.0.0") e fecha a conexão a cada resposta (HTTP/1.0 sem keep-alive),
então TODA requisição para "localhost" espera a tentativa em ::1 falhar (~2 s) antes de cair
para 127.0.0.1. Esse atraso é do ambiente (resolução de nome), não do sistema testado, e
esconderia qualquer diferença entre os endpoints.

Uso (sistema do Pacote A rodando):
    python comum/diagnostico_localhost.py > resultados/diagnostico_localhost.txt
"""
import platform
import socket
import time
from datetime import datetime

import requests

N = 10
print(f"Diagnóstico localhost x 127.0.0.1 - {datetime.now():%Y-%m-%d %H:%M:%S} - {platform.platform()}")
print("getaddrinfo('localhost', 5000):",
      [a[4][0] for a in socket.getaddrinfo("localhost", 5000, type=socket.SOCK_STREAM)])
for host in ("http://localhost:5000", "http://127.0.0.1:5000"):
    s = requests.Session()
    tempos = []
    for _ in range(N):
        t = time.perf_counter()
        r = s.get(host + "/api/disciplinas", timeout=30)
        tempos.append(round((time.perf_counter() - t) * 1000))
    tempos_ord = sorted(tempos)
    print(f"{host:24s} GET /api/disciplinas x{N}: status {r.status_code} | ms = {tempos} | "
          f"mediana = {tempos_ord[N // 2]} ms | Connection: {r.headers.get('Connection')}")
