# Tabelas-resumo (geradas a partir dos CSV do Locust)

Gerado por `consolidar_resultados.py`. Valores = **média das repetições (mín.–máx.)**. p95 e req/s do agregado de cada execução (inclui a rampa). % falhas = falhas técnicas / requisições.

## Exemplo A – Semana do Cliente

| Execução | Usuários (máx.) | Req. | req/s | p95 geral | p95 GET /api/cardapio | p95 POST /api/pedidos | p95 GET /api/pedidos/[id] | p95 GET /api/relatorio/vendas | % falhas | Decisão |
|---|---|---|---|---|---|---|---|---|---|---|
| exemplo_carga (nosso) | 50 | 2780 | 23.1 | 81 | 29 | 49 | 18 | 230 | 0.00 | atende |
| exemplo_estresse (nosso) | 250 | 18842 | 60.7 | 63 | 39 | 60 | 24 | 14000 | 0.00 | nao atende |
| carga.html (kit do professor) | – | 2805 | 23.3 | 70 | 16 | 36 | 4 | 190 | 0.00 | – |
| estresse.html (kit do professor) | – | 18917 | 62.9 | 36 | 16 | 36 | 5 | 13000 | 0.00 | – |

p95 da janela de 10 s no fim de cada degrau do estresse (nosso `exemplo_estresse_stats_history.csv`):

| Usuários | GET /api/cardapio | POST /api/pedidos | GET /api/pedidos/[id] | GET /api/relatorio/vendas | Agregado |
|---|---|---|---|---|---|
| 25 | 32 | 48 | 12 | 170 | 71 |
| 50 | 28 | 44 | 15 | 120 | 100 |
| 75 | 26 | 46 | 12 | 290 | 140 |
| 100 | 30 | 50 | 18 | 400 | 190 |
| 125 | 26 | 48 | 15 | 1000 | 280 |
| 150 | 28 | 50 | 19 | 2100 | 50 |
| 175 | 32 | 53 | 24 | 5200 | 50 |
| 200 | 39 | 56 | 31 | 8300 | 51 |
| 225 | 39 | 62 | 29 | 13000 | 54 |
| 250 | 38 | 61 | 24 | 17892 | 51 |

Primeiro instante (3 s seguidos) com p95 de janela > 500 ms, por endpoint, no estresse:

- GET /api/cardapio: não passou de 500 ms
- POST /api/pedidos: não passou de 500 ms
- GET /api/pedidos/[id]: não passou de 500 ms
- GET /api/relatorio/vendas: t = 124 s, 125 usuários (p95 janela 720 ms)

## Desafio A – Abertura da matrícula

Metas: p95 geral ≤ 800 ms; p95 comprovante ≤ 1500 ms; erros técnicos < 1 %; nunca vagas negativas. 409/422 = regra de negócio (sucesso no Locust), contadas à parte.

| Patamar | Rep. | Usuários (máx.) | p95 geral (ms) | req/s | % falhas | p95 GET /api/disciplinas (ms) | p95 POST /api/matriculas (ms) | p95 GET /api/matriculas/[id]/comprovante (ms) | 201 | 409 | 422 | Interrompidas | Decisão (r1/r2/r3) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Carga (100 alunos) – original, interrompida | 3 | 100 (100–100) | 2700 (1800–3400) | 28.6 (27.7–29.4) | 0.00 (0.00–0.00) | 48 (45–50) | 81 (79–84) | 6700 (6100–7800) | 94 (91–96) | 24 (22–27) | 0 (0–0) | 3 | nao atende / nao atende / nao atende |
| Carga (100 alunos, 2 min) – completa, sem interrupção | 3 | 100 (100–100) | 10000 (10000–10000) | 24.6 (24.3–25.0) | 8.62 (5.45–10.25) | 40 (36–43) | 83 (68–93) | 10000 (10000–10000) | 97 (96–98) | 29 (19–35) | 0 (0–0) | 0 | nao atende / nao atende / nao atende |
| Pico (0→200) – original, interrompido | 3 | 200 (200–200) | 2100 (1600–2800) | 50.9 (48.8–52.6) | 0.25 (0.00–0.49) | 89 (75–97) | 133 (130–140) | 9367 (8200–10000) | 99 (94–101) | 112 (110–114) | 0 (0–0) | 3 | nao atende / nao atende / nao atende |
| Pico (0→200 em 10 s, desce p/ 20) – completo, sem interrupção | 3 | 200 (200–200) | 2600 (1400–3400) | 40.1 (39.9–40.4) | 1.15 (0.91–1.57) | 55 (47–70) | 116 (99–140) | 10000 (10000–10000) | 101 (100–102) | 113 (108–118) | 0 (0–0) | 0 | nao atende / nao atende / nao atende |
| Estresse (+50 a cada 30 s até 400) | 3 | 133 (100–150) | 1600 (1400–1800) | 26.6 (25.8–27.5) | 0.00 (0.00–0.00) | 69 (49–91) | 123 (89–150) | 5900 (4000–7200) | 95 (93–96) | 38 (28–48) | 0 (0–0) | 3 | nao atende / nao atende / nao atende |

### Por execução: metas, respostas de negócio e integridade

| Execução | Usuários | p95 geral | p95 comprovante | erros técnicos % | 201 | 409 vagas | 409 já matric. | 422 | Vagas negativas? | Vagas consumidas = 201? | Interrompida |
|---|---|---|---|---|---|---|---|---|---|---|---|
| desafio_carga_r1 | 100 | 2900 | 6100 | 0.00 | 94 | 27 | 0 | 0 | não | sim | sim: p95 na janela de 10 s = 5200 ms (> 2000 ms) por 10 s seguidos (t=40.3 s, 100 u) |
| desafio_pico_r1 | 200 | 2800 | 10000 | 0.49 | 101 | 114 | 0 | 0 | não | sim | sim: p95 na janela de 10 s = 4800 ms (> 2000 ms) por 10 s seguidos (t=30.2 s, 200 u) |
| desafio_estresse_r1 | 150 | 1600 | 7200 | 0.00 | 95 | 38 | 0 | 0 | não | sim | sim: p95 na janela de 10 s = 5200 ms (> 2000 ms) por 10 s seguidos (t=61.5 s, 150 u) |
| desafio_carga_r2 | 100 | 3400 | 6200 | 0.00 | 91 | 23 | 0 | 0 | não | sim | sim: p95 na janela de 10 s = 4700 ms (> 2000 ms) por 10 s seguidos (t=36.2 s, 100 u) |
| desafio_pico_r2 | 200 | 1900 | 9900 | 0.26 | 101 | 113 | 0 | 0 | não | sim | sim: p95 na janela de 10 s = 6100 ms (> 2000 ms) por 10 s seguidos (t=34.3 s, 200 u) |
| desafio_estresse_r2 | 150 | 1400 | 6500 | 0.00 | 96 | 48 | 0 | 0 | não | sim | sim: p95 na janela de 10 s = 4500 ms (> 2000 ms) por 10 s seguidos (t=65.5 s, 150 u) |
| desafio_carga_r3 | 100 | 1800 | 7800 | 0.00 | 96 | 22 | 0 | 0 | não | sim | sim: p95 na janela de 10 s = 6300 ms (> 2000 ms) por 10 s seguidos (t=50.4 s, 100 u) |
| desafio_pico_r3 | 200 | 1600 | 8200 | 0.00 | 94 | 110 | 0 | 0 | não | sim | sim: p95 na janela de 10 s = 4900 ms (> 2000 ms) por 10 s seguidos (t=33.3 s, 200 u) |
| desafio_estresse_r3 | 100 | 1800 | 4000 | 0.00 | 93 | 28 | 0 | 0 | não | sim | sim: p95 na janela de 10 s = 2700 ms (> 2000 ms) por 10 s seguidos (t=53.4 s, 100 u) |
| desafio_carga_completa_r1 | 100 | 10000 | 10000 | 10.25 | 96 | 35 | 0 | 0 | não | sim | não (critério desligado; condição seria atingida em t=36.2 s, 100 u) |
| desafio_pico_completo_r1 | 200 | 3000 | 10000 | 1.57 | 102 | 118 | 0 | 0 | não | sim | não (critério desligado; condição seria atingida em t=30.1 s, 200 u) |
| desafio_carga_completa_r2 | 100 | 10000 | 10000 | 10.15 | 98 | 32 | 0 | 0 | não | sim | não (critério desligado; condição seria atingida em t=36.2 s, 100 u) |
| desafio_pico_completo_r2 | 200 | 1400 | 10000 | 0.98 | 100 | 114 | 0 | 0 | não | sim | não (critério desligado; condição seria atingida em t=39.3 s, 200 u) |
| desafio_carga_completa_r3 | 100 | 10000 | 10000 | 5.45 | 96 | 19 | 0 | 0 | não | sim | não (critério desligado; condição seria atingida em t=32.2 s, 100 u) |
| desafio_pico_completo_r3 | 200 | 3400 | 10000 | 0.91 | 100 | 108 | 0 | 0 | não | sim | não (critério desligado; condição seria atingida em t=32.2 s, 200 u) |

### Qual endpoint piora primeiro (p95 da janela de 10 s acima do limite por 3 s seguidos)

Limites: oferta e matrícula 800 ms (meta geral), comprovante 1500 ms.

| Execução | GET /api/disciplinas | POST /api/matriculas | GET /api/matriculas/[id]/comprovante |
|---|---|---|---|
| desafio_carga_r1 | não passou | não passou | t=28 s, 100 u (2400 ms) |
| desafio_pico_r1 | não passou | não passou | t=15 s, 200 u (2500 ms) |
| desafio_estresse_r1 | não passou | não passou | t=48 s, 100 u (2000 ms) |
| desafio_carga_r2 | não passou | não passou | t=24 s, 100 u (2200 ms) |
| desafio_pico_r2 | não passou | não passou | t=17 s, 200 u (2000 ms) |
| desafio_estresse_r2 | não passou | não passou | t=53 s, 100 u (1900 ms) |
| desafio_carga_r3 | não passou | não passou | t=31 s, 100 u (1600 ms) |
| desafio_pico_r3 | não passou | não passou | t=17 s, 200 u (2200 ms) |
| desafio_estresse_r3 | não passou | não passou | t=40 s, 100 u (1800 ms) |
| desafio_carga_completa_r1 | não passou | não passou | t=25 s, 100 u (2400 ms) |
| desafio_pico_completo_r1 | não passou | não passou | t=14 s, 200 u (2800 ms) |
| desafio_carga_completa_r2 | não passou | não passou | t=24 s, 100 u (2300 ms) |
| desafio_pico_completo_r2 | não passou | não passou | t=14 s, 200 u (1700 ms) |
| desafio_carga_completa_r3 | não passou | não passou | t=22 s, 100 u (2400 ms) |
| desafio_pico_completo_r3 | não passou | não passou | t=17 s, 200 u (2900 ms) |

### Recuperação do pico completo (depois da descida de 200 para 20 alunos)

Janela de 10 s; t contado a partir da descida. Metas: p95 geral ≤ 800 ms, p95 comprovante ≤ 1500 ms, erros técnicos < 1 %.

| Execução | Descida em t (s) | Duração da fase com 20 u (s) | 1ª janela após a descida: p95 geral / comprovante / % erros | Último instante com comprovante > 1500 ms (s) | Dentro das metas desde (s) | Última janela: p95 geral / comprovante / % erros |
|---|---|---|---|---|---|---|
| desafio_pico_completo_r1 | 42 | 49 | 6400 / 8800 / 0.00 % | 34 | 35 | 260 / 600 / 0.00 % |
| desafio_pico_completo_r2 | 42 | 49 | 7300 / 8400 / 0.00 % | 29 | 30 | 260 / 300 / 0.00 % |
| desafio_pico_completo_r3 | 40 | 51 | 7700 / 9600 / 0.00 % | 35 | 36 | 260 / 480 / 0.00 % |

### Recursos da máquina durante as execuções refeitas (psutil, 1 amostra/s)

CPU do servidor em % da máquina inteira (12 processadores lógicos). A CPU do processo do Locust não foi medida nestas execuções: o python.exe do .venv é um lançador que cria o Python real como processo filho depois que o monitor começou, e o monitor só olhava a árvore inicial (corrigido depois em executar_bateria.py; a CPU da máquina inteira já inclui o Locust).

| Execução | Amostras | CPU máquina pico / média (%) | Memória pico (% / GB) | CPU servidor pico (%) |
|---|---|---|---|---|
| desafio_carga_completa_r1 | 130 | 52.6 / 20.5 | 70.1 / 11.0 | 2.6 |
| desafio_pico_completo_r1 | 91 | 66.3 / 25.7 | 74.2 / 11.63 | 5.5 |
| desafio_carga_completa_r2 | 130 | 52.7 / 21.3 | 75.1 / 11.77 | 3.6 |
| desafio_pico_completo_r2 | 91 | 73.2 / 34.5 | 81.1 / 12.72 | 7.8 |
| desafio_carga_completa_r3 | 130 | 53.7 / 19.5 | 80.6 / 12.64 | 3.5 |
| desafio_pico_completo_r3 | 91 | 51.5 / 24.1 | 77.9 / 12.22 | 7.5 |

p95 da janela de 10 s no fim de cada degrau – desafio_estresse_r1:

| Usuários | GET /api/disciplinas | POST /api/matriculas | GET /api/matriculas/[id]/comprovante | Agregado |
|---|---|---|---|---|
| 50 | 34 | 64 | 660 | 270 |
| 100 | 37 | 63 | 5800 | 4400 |

p95 da janela de 10 s no fim de cada degrau – desafio_estresse_r2:

| Usuários | GET /api/disciplinas | POST /api/matriculas | GET /api/matriculas/[id]/comprovante | Agregado |
|---|---|---|---|---|
| 50 | 37 | 60 | 1300 | 1000 |
| 100 | 39 | 73 | 4000 | 3000 |
| 150 | 110 | 160 | 6000 | 4500 |

p95 da janela de 10 s no fim de cada degrau – desafio_estresse_r3:

| Usuários | GET /api/disciplinas | POST /api/matriculas | GET /api/matriculas/[id]/comprovante | Agregado |
|---|---|---|---|---|
| 50 | 39 | 79 | 850 | 680 |
| 100 | 39 | 63 | 3000 | 2700 |

## Exemplo B – Catálogo

| Execução | Usuários | Req. | req/s | p50 | p95 | p99 | % falhas | 503 | Decisão |
|---|---|---|---|---|---|---|---|---|---|
| exemplo_carga20_r1 | 20 | 3780 | 42.4 | 39 | 47 | 60 | 0.00 | 0 | atende |

## Desafio B – Consulta de minicursos

Metas: p95 ≤ 500 ms e falhas ≤ 1 % (com 20 usuários).

| Patamar | Rep. | Usuários (máx.) | p95 geral (ms) | req/s | % falhas | p95 GET /api/cursos (ms) | p95 GET /api/cursos/1 (ms) | 503 (média) | Interrompidas | Decisão (r1/r2/r3) |
|---|---|---|---|---|---|---|---|---|---|---|
| Verificação inicial (1 u) | 3 | 1 (1–1) | 45 (41–49) | 2.3 (2.2–2.4) | 0.00 (0.00–0.00) | 43 (36–48) | 46 (40–49) | 0 (0–0) | 0 | atende / atende / atende |
| Referência (5 u) | 3 | 5 (5–5) | 42 (38–47) | 11.0 (11.0–11.1) | 0.00 (0.00–0.00) | 42 (38–47) | 42 (38–47) | 0 (0–0) | 0 | atende / atende / atende |
| Carga nominal (20 u) | 3 | 20 (20–20) | 46 (45–47) | 42.7 (42.7–42.8) | 0.00 (0.00–0.00) | 46 (45–47) | 46 (45–46) | 0 (0–0) | 0 | atende / atende / atende |
| Estresse 1 (50 u) | 3 | 50 (50–50) | 83 (81–85) | 103.8 (103.5–104.1) | 0.01 (0.00–0.03) | 83 (81–85) | 83 (82–84) | 1 (0–3) | 0 | atende / atende / atende |
| Estresse 2 (100 u) | 3 | 100 (100–100) | 157 (150–170) | 151.4 (150.4–152.7) | 24.72 (24.65–24.80) | 157 (150–170) | 157 (150–160) | 884 (838–933) | 3 | nao atende / nao atende / nao atende |
| Recuperação (20 u) | 3 | 20 (20–20) | 47 (46–48) | 42.5 (42.5–42.6) | 0.00 (0.00–0.00) | 47 (46–48) | 47 (46–48) | 0 (0–0) | 0 | atende / atende / atende |

### Recuperação (janela de 10 s do `_stats_history.csv` da fase de recuperação)

| Execução | Início após estresse 2 (s) | 1ª janela: p95 / % falhas | Dentro da meta desde (s) | Pior janela p95 / % falhas | Voltou em ≤ 30 s? |
|---|---|---|---|---|---|
| desafio_recuperacao20_r1 | 0 | 50 ms / 0.0 % (t=2 s) | 2 | 50 ms / 0.0 % | sim |
| desafio_recuperacao20_r2 | 0 | 41 ms / 0.0 % (t=2 s) | 2 | 53 ms / 0.0 % | sim |
| desafio_recuperacao20_r3 | 1 | 39 ms / 0.0 % (t=2 s) | 2 | 52 ms / 0.0 % | sim |

## Projeto anterior – Reserva de Laboratórios

Metas próprias (30 u): p95 listagem ≤ 300 ms, p95 reserva ≤ 800 ms, p95 geral ≤ 500 ms, falhas ≤ 0,5 %, nenhuma reserva perdida.

| Patamar | Rep. | Usuários (máx.) | p95 geral (ms) | req/s | % falhas | p95 GET /laboratorios/ (ms) | p95 POST /reservas/ (ms) | p95 GET /reservas/[id] (ms) | Reservas 201 | Perdidas | Reservas no JSON ao fim | Interrompidas | Decisão (r1/r2/r3) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Carga (30 u) | 3 | 30 (30–30) | 45 (44–46) | 14.1 (14.0–14.2) | 2.13 (1.26–2.85) | 15 (14–16) | 56 (52–61) | 32 (31–33) | 384 (375–393) | 30 (28–31) | 355 (347–362) | 0 | nao atende / nao atende / nao atende |
| Estresse 1 (60 u) | 3 | 60 (60–60) | 70 (70–71) | 28.2 (27.9–28.4) | 2.83 (2.43–3.26) | 29 (27–30) | 90 (88–94) | 47 (43–50) | 759 (733–778) | 103 (101–104) | 656 (632–674) | 0 | nao atende / nao atende / nao atende |
| Estresse 2 (120 u) | 3 | 120 (120–120) | 180 (160–200) | 55.8 (55.3–56.0) | 7.06 (6.68–7.41) | 111 (94–130) | 243 (220–260) | 163 (130–190) | 1291 (1254–1332) | 316 (278–350) | 976 (969–982) | 0 | nao atende / nao atende / nao atende |
| Recuperação (30 u) | 3 | 30 (30–30) | 113 (110–120) | 14.2 (14.2–14.3) | 3.00 (2.90–3.13) | 41 (37–47) | 153 (150–160) | 71 (62–77) | 350 (339–365) | 26 (20–30) | 1300 (1294–1304) | 0 | nao atende / nao atende / nao atende |

### Recuperação (30 u logo após o estresse 2, mesmo servidor e mesmo arquivo JSON)

| Execução | Início após estresse 2 (s) | Reservas no JSON no início | 1ª janela: p95 / % falhas | Dentro da meta desde (s) | Pior janela p95 / % falhas | Voltou em ≤ 60 s? |
|---|---|---|---|---|---|---|
| reservas_recuperacao30_r1 | 0 | 969 | 17 ms / 0.0 % | None | 160 ms / 9.03 % | não |
| reservas_recuperacao30_r2 | 0 | 976 | 97 ms / 0.0 % | None | 150 ms / 7.46 % | não |
| reservas_recuperacao30_r3 | 0 | 982 | 55 ms / 0.0 % | None | 170 ms / 5.77 % | não |

### Falhas registradas (todas as execuções do projeto anterior)

- 747x `POST /reservas/`: CatchResponseError('HTTP 500: Internal Server Error')
- 635x `GET /reservas/[id]`: CatchResponseError('reserva confirmada com 201 não encontrada (perda de gravação)')
- 90x `GET /reservas/[id]`: CatchResponseError('HTTP 500')

