# Resumo para o relatório – Trabalho 1 (Testes de desempenho)

Base do relatório final. Todas as medições foram feitas em 03/12/2026, nesta máquina (ver
[`ambiente.txt`](ambiente.txt)), com Locust 2.48. **Cada número abaixo saiu dos CSV/JSON do
Locust**, consolidados por [`consolidar_resultados.py`](consolidar_resultados.py) em
[`tabelas_resumo.md`](tabelas_resumo.md) e [`registro_execucoes.md`](registro_execucoes.md).
Em cada parte, o bloco **Medido** traz só dados; o bloco **Interpretação** traz a leitura da equipe.

Convenções: tabelas com **média das 3 repetições (mín.–máx.)**; p95 e req/s do agregado da
execução inteira (inclui a rampa); "janela" = p95 dos últimos 10 s no `_stats_history.csv`
(gravado com `--csv-full-history`). Critério de interrupção do guia aplicado automaticamente
(`comum/criterio_parada.py`), com uma exceção: a carga e o pico do Desafio A foram **refeitos sem a
interrupção** (`CRITERIO_PARADA=0`), como explicado na seção 2.

Observação de ambiente que vale para todo o Pacote A: os testes usam `http://127.0.0.1:5000`,
não `localhost:5000`. Medido antes das execuções ([`diagnostico_localhost.txt`](diagnostico_localhost.txt)):
`localhost` resolve primeiro para `::1`, o Flask só escuta IPv4 e fecha a conexão a cada
resposta, então toda requisição a `localhost` custava ~2,1 s (mediana 2089 ms contra 45 ms).

---

## 1. Exemplo resolvido A – Semana do Cliente

**Objetivo.** Rodar o script do professor (sem alteração) em carga e estresse, comparar com
`resultados-exemplo/` do kit e achar o gargalo.

**Operações e proporção (do professor).** ClienteApp 90 % (cardápio 5, criar pedido 2, acompanhar
pedido 2; pausa 1–3 s) e Gerente 10 % (relatório de vendas; pausa 2–5 s).
**Metas do script.** p95 geral ≤ 500 ms; erros ≤ 1 %; p95 do relatório ≤ 2000 ms.
**Perfis.** Carga 50 u por 120 s; estresse +25 u a cada 30 s até 250. 1 execução de cada.

### Medido

| Execução | Usuários | Req. | req/s | p95 geral | p95 cardápio | p95 POST pedido | p95 GET pedido | p95 relatório | % falhas |
|---|---|---|---|---|---|---|---|---|---|
| exemplo_carga (nosso) | 50 | 2780 | 23,1 | 81 | 29 | 49 | 18 | 230 | 0,00 |
| carga.html (kit) | 50 | 2805 | 23,3 | 70 | 16 | 36 | 4 | 190 | 0,00 |
| exemplo_estresse (nosso) | 250 | 18842 | 60,7 | 63 | 39 | 60 | 24 | **14000** | 0,00 |
| estresse.html (kit) | 250 | 18917 | 62,9 | 36 | 16 | 36 | 5 | **13000** | 0,00 |

p95 da janela no fim de cada degrau do nosso estresse (ms):

| Usuários | 25 | 50 | 75 | 100 | 125 | 150 | 175 | 200 | 225 | 250 |
|---|---|---|---|---|---|---|---|---|---|---|
| Relatório de vendas | 170 | 120 | 290 | 400 | 1000 | 2100 | 5200 | 8300 | 13000 | 17892 |
| Cardápio | 32 | 28 | 26 | 30 | 26 | 28 | 32 | 39 | 39 | 38 |
| Criar pedido | 48 | 44 | 46 | 50 | 48 | 50 | 53 | 56 | 62 | 61 |

- O relatório passa de 500 ms na janela (3 s seguidos) em t = 124 s, com **125 usuários**; os demais
  endpoints nunca passam de 500 ms.
- SLA do script: carga **aprovada**; estresse **reprovado** só pelo relatório (p95 14000 ms > 2000 ms).
- Critério de interrupção não disparou (pior p95 de janela do agregado = 310 ms).

### Interpretação

- **O gargalo é `GET /api/relatorio/vendas`**: com o mesmo volume de requisições do kit (18842 x 18917),
  ele vai de 120–400 ms até 100 usuários para 17,9 s com 250, enquanto os outros endpoints ficam abaixo
  de 62 ms. No `app.py` ele roda sob uma trava global e o custo cresce com o nº de pedidos acumulados.
- Nossos números seguem os do professor (mesmo nº de requisições e de req/s, mesmo gargalo e mesma
  ordem de grandeza de p95 no relatório); os p95 dos endpoints rápidos são 10–20 ms maiores aqui,
  diferença atribuída à máquina.
- Lição para o desafio: **o agregado esconde o endpoint ruim**. O relatório é ~1 % das requisições, então
  o p95 geral fica em 63 ms e nem o critério do guia (sobre o agregado) dispara. Por isso olhamos p95 por endpoint.

---

## 2. Desafio A – Abertura da matrícula

**Objetivo.** Saber se o portal aguenta a abertura da matrícula (200 alunos entrando quase juntos).
**Operações e proporção.** `GET /api/disciplinas` 60 %, `POST /api/matriculas` 20 %,
`GET /api/matriculas/[id]/comprovante` 20 % (pausa 1–4 s). Justificativa: o aluno atualiza a oferta
muitas vezes para ver as vagas, envia a matrícula uma vez (nova tentativa se receber 409 de vagas
esgotadas) e baixa/reabre o comprovante. Um aluno diferente por usuário virtual (20260001…20260200),
combinações de 2 a 4 disciplinas sem choque de horário.
**Metas (coordenação).** Com 100 alunos por 2 min: p95 geral ≤ 800 ms; p95 do comprovante ≤ 1,5 s;
erros técnicos < 1 %; 409/422 não são erro; nunca vagas negativas.
**Perfis.** Carga 100 alunos até 120 s; pico 0 → 200 em 10 s, mantém até 40 s e desce para 20 até 90 s;
estresse +50 a cada 30 s até 400. 3 repetições de cada.

**Por que a carga e o pico foram refeitos.** Na primeira bateria o critério de interrupção automático
(p95 > 2000 ms por 10 s) estava ligado em todas as execuções, e ele parou as 3 cargas entre 36 e 50 s e
os 3 picos entre 30 e 34 s, ainda com 200 alunos. Com isso a carga não cumpriu os **2 minutos com 100
alunos** que a meta do Desafio A pede, e o pico não chegou à **descida para 20 alunos**, que é justamente
a parte que mostra se o sistema se recupera. No guia, esse critério aparece na seção do Desafio B. Por
isso refizemos carga e pico do Desafio A com o critério **desligado** (`CRITERIO_PARADA=0`: ele só
registra quando a condição teria sido atingida), 3 repetições de cada, sistema zerado antes de cada uma
(`desafio_carga_completa_r1..r3` e `desafio_pico_completo_r1..r3`). As 6 execuções originais
(interrompidas) foram **mantidas** e aparecem abaixo como "original". O **veredito do SLA da carga usa as
execuções completas**. O estresse não foi refeito: ele continua com o critério ligado, como limite de segurança.
Nas execuções refeitas, CPU e memória da máquina foram gravadas a cada 1 s (`*_recursos.csv`); o Epic
Games Launcher foi fechado antes, e o Chrome continuou aberto (ver `ambiente.txt`).

### Medido – por patamar

| Patamar | Usuários atingidos | p95 geral (ms) | req/s | % erros técnicos | p95 oferta | p95 matrícula | p95 comprovante | 201 | 409 | 422 |
|---|---|---|---|---|---|---|---|---|---|---|
| **Carga completa (2 min, sem interrupção)** | 100 | **10000 (10000–10000)** | 24,6 (24,3–25,0) | **8,62 (5,45–10,25)** | 40 (36–43) | 83 (68–93) | **10000 (10000–10000)** | 97 (96–98) | 29 (19–35) | 0 |
| Carga original (interrompida em 36–50 s) | 100 | 2700 (1800–3400) | 28,6 (27,7–29,4) | 0,00 (0,00–0,00) | 48 (45–50) | 81 (79–84) | 6700 (6100–7800) | 94 (91–96) | 24 (22–27) | 0 |
| **Pico completo (0→200→20, sem interrupção)** | 200 | 2600 (1400–3400) | 40,1 (39,9–40,4) | 1,15 (0,91–1,57) | 55 (47–70) | 116 (99–140) | 10000 (10000–10000) | 101 (100–102) | 113 (108–118) | 0 |
| Pico original (interrompido em 30–34 s) | 200 | 2100 (1600–2800) | 50,9 (48,8–52,6) | 0,25 (0,00–0,49) | 89 (75–97) | 133 (130–140) | 9367 (8200–10000) | 99 (94–101) | 112 (110–114) | 0 |
| Estresse | 100–150 | 1600 (1400–1800) | 26,6 (25,8–27,5) | 0,00 (0,00–0,00) | 69 (49–91) | 123 (89–150) | 5900 (4000–7200) | 95 (93–96) | 38 (28–48) | 0 |

409 e 422 ficam fora de "% erros técnicos" (são `resp.success()` no Locust). Todos os 409 foram
"vagas esgotadas"; nenhum "aluno já matriculado" e nenhum 422 (as combinações geradas não têm choque
de horário e têm de 2 a 4 disciplinas).

**Execuções completas: o que aconteceu com o comprovante.**

| Execução | Req. | Comprovantes pedidos | Sem resposta em 10 s (`HTTP 0`) | Comprovantes recebidos/s* | % erros técnicos | Critério teria parado em |
|---|---|---|---|---|---|---|
| carga_completa_r1 | 3162 | 510 | 324 | 0,57 | 10,25 | t = 36 s, 100 u |
| carga_completa_r2 | 3201 | 522 | 325 | 0,61 | 10,15 | t = 36 s, 100 u |
| carga_completa_r3 | 3247 | 505 | 177 | 2,60 | 5,45 | t = 32 s, 100 u |
| pico_completo_r1 | 3639 | 263 | 57 | 3,85 | 1,57 | t = 30 s, 200 u |
| pico_completo_r2 | 3690 | 247 | 36 | 3,85 | 0,98 | t = 39 s, 200 u |
| pico_completo_r3 | 3612 | 262 | 33 | 3,26 | 0,91 | t = 32 s, 200 u |

\* respostas 200 do comprovante por segundo: na carga entre t = 40 e 115 s; no pico durante o platô de
200 alunos (t = 15–42 s).

- Todos os erros técnicos das execuções completas são `HTTP 0` no comprovante: o cliente desistiu depois
  do timeout de 10 s (`TIMEOUT_S` do script). Por isso o p95 do comprovante (e o geral, na carga) fica
  cravado em 10000 ms. Nenhum 5xx; oferta e matrícula nunca passaram de 800 ms na janela de 10 s (p95 da execução ≤ 140 ms).
- Na carga, o p95 de janela do comprovante passa de 1500 ms em t = 22–25 s e chega a 10000 ms por volta de
  t = 55 s, onde fica até o fim dos 2 min (gráfico `desafioA_carga_completa_usuarios_p95_r1.png`).

**Recuperação do pico completo** (janela de 10 s; t contado a partir da descida de 200 para 20 alunos,
que acontece em t = 40–42 s; metas: p95 geral ≤ 800 ms, comprovante ≤ 1500 ms, erros < 1 %):

| Execução | 1ª janela depois da descida: p95 geral / comprovante | Último instante com comprovante > 1500 ms | Dentro das metas desde | Última janela (20 alunos) |
|---|---|---|---|---|
| pico_completo_r1 | 6400 / 8800 ms | 34 s | **35 s** | 260 / 600 ms, 0 % erros |
| pico_completo_r2 | 7300 / 8400 ms | 29 s | **30 s** | 260 / 300 ms, 0 % erros |
| pico_completo_r3 | 7700 / 9600 ms | 35 s | **36 s** | 260 / 480 ms, 0 % erros |

A fase com 20 alunos durou 49–51 s; nas 3 repetições o sistema voltou às metas **30–36 s depois da
descida** e ficou dentro delas até o fim.

**Recursos da máquina nas execuções refeitas** (psutil, 1 amostra/s; `*_recursos.csv`):

| Execução | CPU máquina pico / média | Memória pico | CPU do servidor (pico, % da máquina) |
|---|---|---|---|
| carga_completa_r1 / r2 / r3 | 52,6 / 20,5 % · 52,7 / 21,3 % · 53,7 / 19,5 % | 70,1 % (11,0 GB) · 75,1 % (11,8 GB) · 80,6 % (12,6 GB) | 2,6 · 3,6 · 3,5 % |
| pico_completo_r1 / r2 / r3 | 66,3 / 25,7 % · 73,2 / 34,5 % · 51,5 / 24,1 % | 74,2 % (11,6 GB) · 81,1 % (12,7 GB) · 77,9 % (12,2 GB) | 5,5 · 7,8 · 7,5 % |

A CPU do processo do Locust não foi separada nestas execuções (o monitor não enxergou o processo filho
criado pelo lançador do `.venv`; corrigido depois). A CPU da máquina inteira inclui o Locust.

**Interrupções das execuções originais (critério do guia: p95 > 2000 ms por 10 s) – as 9 foram interrompidas:**

| Teste | r1 | r2 | r3 |
|---|---|---|---|
| Carga | t = 40 s, 100 u (janela 5200 ms) | t = 36 s, 100 u (4700 ms) | t = 50 s, 100 u (6300 ms) |
| Pico | t = 30 s, 200 u (4800 ms) | t = 34 s, 200 u (6100 ms) | t = 33 s, 200 u (4900 ms) |
| Estresse | t = 62 s, 150 u (5200 ms) | t = 66 s, 150 u (4500 ms) | t = 53 s, 100 u (2700 ms) |

**Qual endpoint piora primeiro.** Primeiro instante com p95 de janela acima do limite por 3 s
seguidos (oferta e matrícula: 800 ms; comprovante: 1500 ms):

- Comprovante: carga em t = 24–31 s com 100 u; pico em t = 15–17 s com 200 u; estresse em t = 40–53 s
  com **100 u** (no 2º degrau). Oferta e matrícula **não passaram** do limite em nenhuma das 9 execuções.
- p95 da janela no fim de cada degrau do estresse (ms):

| Degrau | Oferta (r1/r2/r3) | Matrícula (r1/r2/r3) | Comprovante (r1/r2/r3) | Agregado (r1/r2/r3) |
|---|---|---|---|---|
| 50 alunos | 34 / 37 / 39 | 64 / 60 / 79 | 660 / 1300 / 850 | 270 / 1000 / 680 |
| 100 alunos | 37 / 39 / 39 | 63 / 73 / 63 | 5800 / 4000 / 3000 | 4400 / 3000 / 2700 |
| 150 alunos | – / 110 / – | – / 160 / – | – / 6000 / – | – / 4500 / – |

("–": a r1 foi interrompida ~1,5 s depois de chegar a 150 alunos, antes de 5 s no degrau; a r3 foi
interrompida ainda no degrau de 100 e não chegou a 150.)

- Vazão do comprovante: 2,99–3,46 req/s no agregado de cada execução; **3,83–4,03 comprovantes
  concluídos por segundo** nos 2/3 finais das cargas, com a fila cheia.
- Falhas técnicas do pico: 10 (r1) e 6 (r2) `HTTP 0` no comprovante, todas nos últimos 2 s da execução:
  requisições ainda na fila quando terminou o `--stop-timeout` de 15 s, depois de o critério já ter
  parado o teste. Nenhum 5xx em nenhuma execução.

**Integridade das vagas (todas as 9 execuções):** nenhuma disciplina com vagas negativas; vagas
consumidas no servidor = soma das disciplinas das respostas 201, sem divergência (`*_integridade.json`).

### Respostas às perguntas do guia (interpretação sobre os dados acima)

- **O SLA foi atendido?** **Não.** O veredito usa a **carga completa** (100 alunos por 2 min, sem
  interrupção): nas 3 repetições o p95 geral e o do comprovante ficaram em 10000 ms (metas 800 e 1500 ms),
  e os erros técnicos em 5,45–10,25 % (meta < 1 %), todos por comprovantes sem resposta em 10 s. Ou seja,
  com a carga completa **as três metas de tempo e erro falham**; nas execuções originais, cortadas antes
  de 50 s, só as de tempo falhavam (0 % de erros), porque a fila ainda não tinha chegado a 10 s. O pico
  completo também reprovou (erros 0,91–1,57 %, comprovante 10000 ms) e o estresse idem. A regra "nunca
  vagas negativas" foi respeitada em todas as 15 execuções.
- **O sistema se recupera depois do pico?** **Sim, mas devagar:** depois da descida para 20 alunos, o
  comprovante ainda leva 30–36 s para voltar a ≤ 1500 ms, tempo de esvaziar a fila acumulada com 200 alunos
  (a ~4 comprovantes/s). Depois disso o sistema fica estável dentro das metas (p95 geral 260 ms, 0 % erros).
  Nada precisou ser reiniciado.
- **Qual endpoint piora primeiro e a partir de quantos alunos?** O **comprovante**. Com 50 alunos ele já
  tem p95 de janela de 660–1300 ms (dentro de 1,5 s, mas puxando o agregado para até 1000 ms no r2), e
  com **100 alunos** passa de 1,5 s nas 3 repetições do estresse (3000–5800 ms). Oferta e matrícula
  continuam abaixo de 160 ms até 150 alunos. A vazão do comprovante para em ~4/s, que é exatamente o
  teto de uma trava de instância única com 0,25 s por geração (1 / 0,25 s): a partir daí o tempo cresce
  só por fila.
- **A carga completa mostra um efeito que as execuções cortadas escondiam.** Quando a espera passa de 10 s,
  o aluno desiste (`HTTP 0`), mas o pedido continua na fila do servidor e ainda ocupa a trava. Na carga
  completa, só 0,57–0,61 comprovante/s chegou ao aluno em r1 e r2 (2,60/s em r3), contra ~3,85/s no platô
  do pico. É compatível com a trava gastando a maior parte dos ~4/s em pedidos que ninguém espera mais:
  o atendimento útil desaba justamente quando a carga dura mais. A CPU da máquina ficou em média em
  20–35 % e o servidor usou no máximo 7,8 % da máquina: **o gargalo é a trava, não a CPU**.
- **Melhoria recomendada.** Tirar a geração do comprovante do caminho síncrono e da trava única: gerar
  o comprovante **uma vez**, no momento da matrícula 201 (ele não muda depois), guardar e servir a cópia;
  ou usar um conjunto de geradores em paralelo / fila assíncrona com aviso "comprovante disponível em
  instantes". Como medida imediata, limitar novas tentativas de download no cliente. Depois, repetir
  a carga de 100 alunos para confirmar.
- Lição de modelagem: o ponto de quebra depende da proporção escolhida (20 % de downloads). Com menos
  downloads por aluno a fila demoraria mais a se formar, mas o teto de ~4 comprovantes/s medido não muda:
  ele é do sistema, não do script.

---

## 3. Exemplo resolvido B – Catálogo da biblioteca

**Objetivo / operação.** `GET /api/livros?q=software`, 20 leitores, pausa 0,2–0,6 s; sucesso = 200,
`total` > 0 e `itens` não vazio. Comando do guia (`-u 20 -r 2 -t 90s --stop-timeout 5s`).
**Meta (README do kit).** p95 ≤ 500 ms e falhas ≤ 1 % com 20 usuários.

### Medido

| Execução | Usuários | Req. | req/s | p50 | p95 | p99 | % falhas | 503 |
|---|---|---|---|---|---|---|---|---|
| exemplo_carga20_r1 | 20 | 3780 | 42,4 | 39 | 47 | 60 | 0,00 | **0** |

### Interpretação

Com 20 leitores o catálogo atende à meta com folga e **não houve nenhum 503**: a demanda simultânea
ficou abaixo do limite artificial de 4 consultas (cada uma leva ~30 ms). O 503 é a evidência de
sobrecarga que o servidor dá de propósito, e ele aparece no Desafio B a partir de 50 usuários.

---

## 4. Desafio B – Consulta de minicursos

**Operações e proporção (do guia).** `GET /api/cursos` 70 % (200, `total` = 3, curso "Python" presente)
e `GET /api/cursos/1` 30 % (200, id = 1, nome = Python, vagas = 2). Pausa 0,2–0,6 s.
**Metas.** Com 20 usuários: p95 ≤ 500 ms e falhas ≤ 1 %; depois do estresse, voltar a isso em até 30 s.
**Perfis.** 1 u (15 s), 5 u, 20 u, 50 u, 100 u e recuperação 20 u (90 s cada), 3 repetições; a
recuperação roda logo depois do estresse 2, no mesmo servidor.

### Medido

| Patamar | Usuários | p95 geral (ms) | req/s | % falhas | p95 /api/cursos | p95 /api/cursos/1 | 503 | Decisão |
|---|---|---|---|---|---|---|---|---|
| Verificação inicial | 1 | 45 (41–49) | 2,3 (2,2–2,4) | 0,00 | 43 (36–48) | 46 (40–49) | 0 | atende ×3 |
| Referência | 5 | 42 (38–47) | 11,0 (11,0–11,1) | 0,00 | 42 (38–47) | 42 (38–47) | 0 | atende ×3 |
| Carga nominal | 20 | 46 (45–47) | 42,7 (42,7–42,8) | 0,00 | 46 (45–47) | 46 (45–46) | 0 | atende ×3 |
| Estresse 1 | 50 | 83 (81–85) | 103,8 (103,5–104,1) | 0,01 (0,00–0,03) | 83 (81–85) | 83 (82–84) | 1 (0–3) | atende ×3 |
| Estresse 2 | 100 | 157 (150–170) | 151,4 (150,4–152,7) | **24,72 (24,65–24,80)** | 157 (150–170) | 157 (150–160) | 884 (838–933) | **não atende ×3** |
| Recuperação | 20 | 47 (46–48) | 42,5 (42,5–42,6) | 0,00 | 47 (46–48) | 47 (46–48) | 0 | atende ×3 |

- **Estresse 2 interrompido nas 3 repetições** pelo critério do guia (falhas da janela de 10 s ≈ 30,5–30,7 %
  > 20 % por 10 s seguidos), em t = 23,2 / 22,2 / 21,2 s, com 100 usuários. Todas as falhas são HTTP 503.
- Recuperação: começou 0–1 s depois do fim do estresse 2; a **primeira janela de 10 s já estava dentro
  da meta** (dentro desde t = 1 s nas 3) e a pior janela foi 50–53 ms com 0 % de falhas.

### Respostas (interpretação)

- **Primeiro patamar que viola a meta: estresse 2, com 100 usuários** (24,7 % de falhas, todas 503).
  Com 50 usuários ainda atende (0,01 % de falhas, p95 83 ms).
- O p95 nunca chegou perto de 500 ms (máx. 170 ms): o servidor **não fica lento, ele recusa**. Acima de
  4 consultas simultâneas espera até 100 ms por uma vaga e responde 503. Por isso a vazão ainda sobe de
  103,8 para 151,4 req/s entre 50 e 100 usuários, mas cerca de 1/4 delas é recusa.
- **Recuperação: sim, em menos de 30 s** (imediata dentro da resolução da janela de 10 s), nas 3 repetições.
  Faz sentido porque o sistema não guarda fila nem estado entre as consultas.
- Limitação da medida de recuperação: a recuperação é um novo processo do Locust (0–1 s de intervalo) e a
  janela tem 10 s, então a resolução é de ~10 s. Não dá para ver comportamento abaixo disso.

---

## 5. Projeto anterior – Sistema de Reserva de Laboratórios

**Objetivo.** Ver se a API (FastAPI + Uvicorn, persistência em arquivos JSON) aguenta o início do
semestre, com professores consultando laboratórios e reservando aulas ao mesmo tempo.
**Operações e proporção.** `GET /laboratorios/` 60 %, `POST /reservas/` 30 %, `GET /reservas/[id]` 10 %
(pausa 1–3 s). Cada usuário é um solicitante diferente, com datas futuras próprias (sem conflito).
**Metas próprias (30 u).** p95 listagem ≤ 300 ms; p95 reserva ≤ 800 ms; p95 geral ≤ 500 ms; falhas ≤ 0,5 %;
**nenhuma reserva perdida**. Recuperação: voltar a isso em até 60 s com 30 u depois do estresse 2.
Justificativas no `plano_de_desempenho.md`.
**Perfis.** Carga 30 u, estresse 1 60 u, estresse 2 120 u, recuperação 30 u (90 s cada), 3 repetições,
cópia nova e vazia dos JSON antes de cada uma, exceto a recuperação (mesmo servidor do estresse 2).

### Medido

| Patamar | Usuários | p95 geral | req/s | % falhas | p95 listagem | p95 reserva | p95 consulta | Reservas 201 | Perdidas | Reservas no JSON ao fim |
|---|---|---|---|---|---|---|---|---|---|---|
| Carga | 30 | 45 (44–46) | 14,1 (14,0–14,2) | **2,13 (1,26–2,85)** | 15 (14–16) | 56 (52–61) | 32 (31–33) | 384 (375–393) | **30 (28–31)** | 355 (347–362) |
| Estresse 1 | 60 | 70 (70–71) | 28,2 (27,9–28,4) | 2,83 (2,43–3,26) | 29 (27–30) | 90 (88–94) | 47 (43–50) | 759 (733–778) | 103 (101–104) | 656 (632–674) |
| Estresse 2 | 120 | 180 (160–200) | 55,8 (55,3–56,0) | 7,06 (6,68–7,41) | 111 (94–130) | 243 (220–260) | 163 (130–190) | 1291 (1254–1332) | 316 (278–350) | 976 (969–982) |
| Recuperação | 30 | 113 (110–120) | 14,2 (14,2–14,3) | 3,00 (2,90–3,13) | 41 (37–47) | 153 (150–160) | 71 (62–77) | 350 (339–365) | 26 (20–30) | 1300 (1294–1304) |

"Perdidas" = respostas 201 recebidas menos reservas novas encontradas no arquivo ao final.
Nenhuma execução foi interrompida pelo critério do guia.

Falhas somadas das 12 execuções: **747 HTTP 500 em `POST /reservas/`**, **635 "reserva confirmada com 201
não encontrada"** (404 em `GET /reservas/[id]`) e **90 HTTP 500 em `GET /reservas/[id]`**. Nos logs do
Uvicorn há exatamente **837 `json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)`**
em `reserva_repo._load` (= 747 + 90), ver [`projeto-anterior/causa_http500.txt`](projeto-anterior/causa_http500.txt).

Recuperação (começou 0 s após o estresse 2, com 969–982 reservas no arquivo): p95 geral 110–120 ms,
mas falhas de 2,90–3,13 % e pior janela com 5,8–9,0 % de falhas; **nunca** ficou dentro de 0,5 % até o fim.

Os JSON originais do repositório não mudaram: `git status` em
`Testes Funcionais/projeto-anterior/Sistema-Reserva-Laboratorio/data/` vazio após as 12 execuções.

### Respostas (interpretação)

- **Tempo de resposta:** as metas de p95 foram atendidas em **todos** os patamares, até 120 usuários
  (listagem ≤ 130 ms, reserva ≤ 260 ms, geral ≤ 200 ms).
- **Primeiro patamar que viola a meta: já a carga de 30 usuários**, por falhas (1,26–2,85 % > 0,5 %) e por
  **reservas perdidas (28–31 por execução, ~8 % das confirmadas)**. Isso é um **defeito de concorrência**, não
  lentidão: o repositório relê e regrava o arquivo JSON inteiro a cada operação, sem trava. Uma leitura
  que pega o arquivo no meio da regravação recebe um arquivo vazio (`JSONDecodeError` → 500), e duas
  reservas gravadas ao mesmo tempo se sobrescrevem: o usuário recebe 201, mas a reserva some. As falhas
  crescem com a concorrência (2,1 % → 2,8 % → 7,1 %).
- **Recuperação: não.** O p95 voltou a valores baixos, mas as falhas continuaram ~3 %, porque a causa
  (gravação concorrente) não depende de sobrecarga. Além disso, com o arquivo já com ~1000 reservas, a
  reserva ficou mais lenta que na carga (p95 153 ms contra 56 ms): o custo de cada operação cresce com o
  volume do arquivo, que permanece entre as fases.
- **Melhoria recomendada:** trocar a persistência em JSON por um banco com transação (ex.: SQLite, que a
  equipe já usou na disciplina) ou, no mínimo, serializar o acesso aos arquivos com uma trava e gravar
  de forma atômica (arquivo temporário + renomear). Depois, repetir a carga de 30 u e conferir
  "201 = reservas no arquivo".

---

## 6. Dificuldades e limitações

- **Uma máquina só:** servidor e Locust no mesmo notebook (i7-1255U), disputando CPU com programas abertos
  em segundo plano (Chrome, Epic Games Launcher). Os números servem para comparar patamares, não para
  estimar capacidade de produção.
- **`localhost` x `127.0.0.1`** no Pacote A (seção inicial): sem esse ajuste, todas as medições do Pacote A
  ficariam presas em ~2 s pelo ambiente, não pelo sistema.
- **Execuções interrompidas pelo critério do guia:** as 9 originais do Desafio A e o estresse 2 do Desafio B (3).
  A carga e o pico do Desafio A foram **refeitos sem a interrupção** (seção 2) para cumprir os 2 min e chegar
  à descida; as originais foram mantidas. O estresse do Desafio A continua interrompido e não passou de 150
  alunos (não chegou a 400). Os números das execuções interrompidas cobrem só até a interrupção.
- **p95 e req/s do agregado incluem a rampa** (10 s no Pacote B e no projeto). Para o comportamento estável
  usamos a janela de 10 s do `_stats_history.csv`.
- **Proporção efetiva ≠ nominal** no Desafio A e no projeto: quem não tem matrícula/reserva e sorteia
  "comprovante"/"acompanhar" consulta a oferta/listagem. Os CSV trazem as contagens reais.
- **Desafio A:** do 201º usuário em diante não há aluno válido; no estresse esses usuários só consultariam a
  oferta. Na prática o estresse foi interrompido com no máximo 150 usuários, então todos tinham aluno.
- **Projeto anterior:** persistência em JSON (sem banco), servidor Uvicorn com 1 processo, dados vazios no
  início de cada execução (o arquivo cresce durante o teste, então o volume não é constante); a recuperação
  herda o arquivo do estresse 2 de propósito.
- **Recuperação:** medida por um novo processo do Locust logo após o estresse (0–1 s de intervalo), com
  resolução de ~10 s (janela do Locust).
- **CPU e memória** foram registradas (psutil, 1 amostra/s) **só nas 6 execuções refeitas do Desafio A**:
  CPU da máquina com pico de 51–73 % e média de 20–35 %, memória com pico de 70–81 % (11,0–12,7 GB de
  15,7 GB). Nas demais execuções não houve monitor, então não há evidência registrada de CPU/memória
  nelas; não houve travamento observável. O Chrome continuou aberto também nas execuções refeitas.

---

## 7. Figuras sugeridas para o relatório

HTML do Locust (1 por parte):

| Parte | Arquivo | Por quê |
|---|---|---|
| Exemplo A | [`pacote-A/exemplo_estresse.html`](pacote-A/exemplo_estresse.html) | mostra o relatório de vendas disparando enquanto o resto fica estável |
| Desafio A | [`pacote-A/desafio_carga_completa_r1.html`](pacote-A/desafio_carga_completa_r1.html) | os 2 min completos com 100 alunos: o comprovante vira fila e chega ao timeout de 10 s |
| Desafio A | [`pacote-A/desafio_pico_completo_r1.html`](pacote-A/desafio_pico_completo_r1.html) | pico até 200 e descida para 20: a recuperação depois que a fila esvazia |
| Desafio A | [`pacote-A/desafio_estresse_r2.html`](pacote-A/desafio_estresse_r2.html) | o estresse que foi mais longe (150 alunos) |
| Exemplo B | [`pacote-B/exemplo_carga20_r1.html`](pacote-B/exemplo_carga20_r1.html) | carga nominal, sem 503 |
| Desafio B | [`pacote-B/desafio_estresse100_r1.html`](pacote-B/desafio_estresse100_r1.html) | primeiro patamar que viola a meta: 503 e interrupção |
| Projeto anterior | [`projeto-anterior/reservas_estresse120_r1.html`](projeto-anterior/reservas_estresse120_r1.html) | falhas 500 e reservas perdidas crescendo com a concorrência |

Gráficos gerados por [`gerar_graficos.py`](gerar_graficos.py) em [`graficos/`](graficos/):
`desafioA_carga_completa_usuarios_p95_r1..r3.png` e `desafioA_pico_completo_usuarios_p95_r1..r3.png`
(usuários, p95 da janela por endpoint e CPU da máquina), `desafioA_estresse_usuarios_p95_r1..r3.png`, `desafioB_p95|reqs|falhas_por_patamar.png`,
`projeto_p95|reqs|falhas_por_patamar.png`.
