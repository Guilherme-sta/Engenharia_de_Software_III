# Plano de Teste de Desempenho (Trabalho 1)

Baseado em `04_Modelos/Modelo_Plano_e_Relatorio_Desempenho.md` do kit do professor.
**Este plano foi escrito antes das execuções oficiais.** Os resultados ficam em
`resultados/` e a análise em `resultados/RESUMO_PARA_RELATORIO.md`.

Equipe: Guilherme Alves Barbosa (2025111TADS0010) e Matheus Ylan Araújo Moraes (2025111TADS0039)
Pacotes/Projeto: Pacote A (Sabor Express + Matrícula), Pacote B (Biblioteca + Minicursos) e
Sistema de Reserva de Laboratórios (projeto anterior). Data: 03/12/2026

Ferramenta: **Locust 2.48 (Python 3.11)**, modo `--headless`, um processo, servidor e gerador
de carga na mesma máquina (ver seção 2).

---

## 0. Regras que valem para todas as partes

| Item | Decisão |
|---|---|
| Alvo | Somente sistemas rodando nesta máquina (127.0.0.1). Nenhuma carga em terceiros. |
| Estado inicial | Zerado antes de **cada** execução. Pacote A: `POST /api/admin/reset`. Pacote B: `POST /api/reset` (o README do kit; as consultas de cursos não mudam estado). Projeto anterior: servidor reiniciado com **cópia nova** dos JSON (`subir_servidor.ps1`). |
| Uma execução por vez | O sistema roda em outro processo, em segundo plano; nada mais pesado é iniciado durante as execuções. `executar_bateria.py` automatiza a sequência. |
| Verificações | Todo script confere **status HTTP e conteúdo** (não só tempo). |
| Saídas | `--html` + `--csv` + `--csv-full-history` por execução, com nome por repetição (`_r1`, `_r2`, `_r3`). O `--csv-full-history` é necessário porque só com ele o `_stats_history.csv` traz o p95 da **janela móvel de 10 s** (sem ele o Locust grava o p95 acumulado) e uma linha por endpoint. |
| Critério de interrupção (guia) | Parar se a máquina ficar instável, se as falhas passarem de **20 % por 10 s** ou se o **p95 passar de 2000 ms por 10 s**. Aplicado automaticamente em todas as execuções pelo módulo `comum/criterio_parada.py` (janela de 10 s do agregado, verificada a cada 1 s; 10 verificações seguidas acima do limite encerram o teste). O motivo, o tempo e o nº de usuários ficam em `<execução>_criterio.json`. Não é obrigatório derrubar o sistema. |
| Endereço do Pacote A | `http://127.0.0.1:5000` em vez de `http://localhost:5000`. Diagnóstico medido antes das execuções (`resultados/diagnostico_localhost.txt`): nesta máquina `localhost` resolve primeiro para `::1`, o Flask escuta só em IPv4 e fecha a conexão a cada resposta, então **toda** requisição para `localhost` gastava ~2,1 s esperando a falha do IPv6 (mediana 2089 ms contra 45 ms em 127.0.0.1). Continua sendo a máquina local. |

---

## 1. Plano

### 1.1 Exemplo resolvido A: Semana do Cliente (script do professor, sem alteração)

| Item | Preenchimento |
|---|---|
| Pergunta / hipótese | Com 50 clientes simultâneos, a lanchonete atende p95 ≤ 500 ms e erros ≤ 1 %? Qual endpoint é o gargalo quando a carga sobe? Hipótese (lida no `app.py`): o relatório de vendas, que usa uma trava global e fica mais lento conforme cresce o nº de pedidos. |
| Operações e proporção | Definidas pelo professor. ClienteApp (peso 9, pausa 1–3 s): `GET /api/cardapio` 5, `POST /api/pedidos` 2, `GET /api/pedidos/[id]` 2. Gerente (peso 1, pausa 2–5 s): `GET /api/relatorio/vendas`. |
| Verificações de conteúdo | As do script do professor (status 201 no POST; demais só status). Mantidas como estão porque o exemplo não pode ser alterado. |
| Perfis | Carga: 50 usuários por 120 s. Estresse: +25 usuários a cada 30 s até 250 (ou até o critério de interrupção). |
| Repetições | 1 de cada (o exemplo serve de modelo e não é avaliado sozinho; o guia pede rodar e comparar). |
| Metas (SLA do script) | p95 geral ≤ 500 ms; erros ≤ 1 %; p95 do relatório ≤ 2000 ms. |
| Comparação | Com `resultados-exemplo/carga.html` e `estresse.html` do kit. |

### 1.2 Desafio A: Abertura da matrícula

| Item | Preenchimento |
|---|---|
| Pergunta / hipótese | Quando a matrícula abre e os alunos entram juntos, o portal atende às metas da coordenação? Hipótese: a consulta da oferta e a matrícula aguentam, mas o comprovante, que no `app.py` passa por um gerador de PDF de instância única (trava + 0,25 s), vira fila e estoura a meta de 1,5 s antes dos outros endpoints. |
| Operações e proporção | `GET /api/disciplinas` **60 %** (peso 6), `POST /api/matriculas` **20 %** (peso 2), `GET /api/matriculas/[id]/comprovante` **20 %** (peso 2). Pausa de 1 a 4 s. |
| Justificativa da proporção | Na abertura, o que o aluno mais faz é **atualizar a oferta** para ver as vagas restantes, antes e depois de tentar (por isso 3x as outras ações). Cada aluno **envia a matrícula uma vez** (mais uma nova tentativa quando recebe 409 de vagas esgotadas) e **baixa/reabre o comprovante** uma ou duas vezes. Regra de coerência: quem ainda não se matriculou e sorteia "comprovante" volta para a oferta; quem já se matriculou e sorteia "matricular" também volta para a oferta. Por isso a proporção **efetiva** puxa para a oferta; ela é medida nos CSV. |
| Verificações de conteúdo | Oferta: 200, as 7 disciplinas e **nenhuma vaga negativa**. Matrícula: 201 com `id`, comprovante `COMP-NNNNNN`, mesmo aluno e mesmas disciplinas; **409 e 422 = `resp.success()` e contados à parte, por motivo** (409 vagas esgotadas, 409 aluno já matriculado, 422 por mensagem); outro status, 5xx ou timeout (10 s) = falha técnica. Comprovante: 200, `COMP-NNNNNN`, mesmo id, aluno e disciplinas. `name=` agrupa `/api/matriculas/[id]/comprovante`. |
| Massa de dados | Um aluno diferente por usuário virtual, de 20260001 a 20260200 (faixa do `app.py`), sem repetir. Combinações de 2 a 4 disciplinas, **no máximo uma por horário** (ES3 e RED são ambas SEG-19h; as demais têm horários distintos), sorteadas com semente = nº do aluno. Ao receber 409 de vagas esgotadas o aluno troca a combinação; sem disciplina com vaga, desiste. Do 201º usuário virtual em diante (só no estresse) não há aluno válido: esses usuários só consultam a oferta (acessos extras: calouros, abas, visitantes), para não repetir aluno. |
| Perfis | **Carga**: 100 alunos (10/s) até 120 s. **Pico**: 0 → 200 alunos em 10 s (20/s), mantém até 40 s, desce para 20 e observa até 90 s. **Estresse**: degraus de +50 alunos a cada 30 s (50 … 400) ou até o critério de interrupção. `LoadTestShape` escolhido por `TIPO_TESTE`. |
| Repetições | 3 de cada perfil (`carga_r1..r3`, `pico_r1..r3`, `estresse_r1..r3`), intercaladas (r1 de todos, depois r2, depois r3) e com o sistema zerado antes de cada uma. |
| Metas (SLA da coordenação) | Com 100 alunos por 2 min: **p95 geral ≤ 800 ms**, **p95 do comprovante ≤ 1,5 s**, **erros técnicos (5xx, timeout) < 1 %**. 409/422 não contam como erro técnico. **Nunca vagas negativas.** As mesmas metas são usadas como referência no pico e no estresse. |
| Integridade | Ao final (`test_stop`), `GET /api/disciplinas`: nenhuma vaga negativa e vagas consumidas no servidor = soma das disciplinas das respostas 201. Totais de 201, 409 e 422 em `<execução>_integridade.json`. |
| Critério de parada | O do guia (seção 0). Se ele disparar na carga, isso também é evidência de que o SLA não foi atendido. **Revisão posterior às execuções (03/12/2026):** no guia esse critério está na seção do Desafio B; como ele cortou a carga antes dos 2 min e o pico antes da descida para 20, carga e pico do Desafio A foram refeitos com o critério desligado (`CRITERIO_PARADA=0`, só registra) em `desafio_carga_completa_r*` e `desafio_pico_completo_r*`. O estresse segue com o critério. |
| Perguntas a responder | O SLA foi atendido em cada teste? Qual endpoint piora primeiro e a partir de quantos alunos (pelo `_stats_history.csv` por endpoint)? Que melhoria recomendamos? |

### 1.3 Exemplo resolvido B: Catálogo da biblioteca (script do professor, sem alteração)

| Item | Preenchimento |
|---|---|
| Pergunta / hipótese | Com 20 leitores, a busca no catálogo atende p95 ≤ 500 ms e falhas ≤ 1 %? |
| Operação | `GET /api/livros?q=software` (100 %), pausa 0,2 a 0,6 s. Sucesso: 200, `total` > 0 e `itens` não vazio. |
| Perfil | Comando do guia: `-u 20 -r 2 -t 90s --stop-timeout 5s`, arquivo `exemplo_carga20_r1`. |
| Observação | O servidor limita a 4 consultas simultâneas e responde 503 acima disso: **503 é evidência de sobrecarga, não erro do script**. Registrar se houve. |

### 1.4 Desafio B: Consulta de minicursos

| Item | Preenchimento |
|---|---|
| Pergunta / hipótese | Com 20 usuários a consulta de minicursos atende p95 ≤ 500 ms e falhas ≤ 1 %? Em que patamar deixa de atender? Volta às metas em até 30 s depois do estresse? Hipótese: o limite artificial de 4 consultas simultâneas (com 30 ms cada) faz aparecer 503 quando a demanda simultânea passa de 4, o que deve acontecer entre 50 e 100 usuários. |
| Operações e proporção | `GET /api/cursos` **70 %** (peso 7) e `GET /api/cursos/1` **30 %** (peso 3), definidos pelo guia: a listagem é a porta de entrada e o detalhe só é aberto por parte de quem lista. |
| Verificações de conteúdo | Listagem: 200, `total` = 3, 3 itens e o curso esperado "Python" (id 1), com Java e Testes de Software. Detalhe: 200, `id` = 1, `nome` = Python, `vagas` = 2. Timeout 5 s. 503 = falha (sobrecarga). |
| Think time | 0,2 a 0,6 s (igual ao exemplo). |
| Perfis | Verificação inicial 1 u (r=1) 15 s; Referência 5 u (r=1) 90 s; Carga nominal 20 u (r=2) 90 s; Estresse 1 50 u (r=5) 90 s; Estresse 2 100 u (r=10) 90 s; Recuperação 20 u (r=2) 90 s. `--stop-timeout 5s`. |
| Sequência | Em cada repetição as 6 fases rodam em ordem, no mesmo servidor; **a recuperação roda logo depois do estresse 2, sem reiniciar o servidor** (o `POST /api/reset` antes dela só zera inscrições e não reinicia nada). |
| Repetições | 3 de cada fase (`desafio_<fase>_r1..r3`). |
| Metas | Com 20 usuários: **p95 ≤ 500 ms e falhas ≤ 1 %**. Depois do estresse: **voltar a essas metas em até 30 s** com 20 usuários. |
| Como medir a recuperação | No `_stats_history.csv` da recuperação (janela de 10 s), o primeiro instante a partir do qual a janela fica com p95 ≤ 500 ms e falhas ≤ 1 % até o fim. Limitação já prevista: a janela de 10 s e a rampa de 10 s limitam a resolução a cerca de 10 s. |
| Perguntas | Primeiro patamar que viola a meta (ou "não atingido até 100 usuários"); recuperação. |

### 1.5 Projeto anterior: Sistema de Reserva de Laboratórios

| Item | Preenchimento |
|---|---|
| Sistema | API FastAPI desenvolvida em ES II (cópia em `Testes Funcionais/projeto-anterior/Sistema-Reserva-Laboratorio/`, **sem alteração**), Uvicorn com 1 processo em `http://127.0.0.1:8001`. Persistência em **arquivos JSON** relidos e regravados inteiros a cada operação. |
| Pergunta / hipótese | No início do semestre, professores e coordenadores consultam os laboratórios e fazem as reservas das aulas ao mesmo tempo. Com **30 usuários simultâneos** o sistema atende às metas abaixo? Hipótese: atende com 30, mas como cada reserva relê e regrava o arquivo inteiro, o tempo cresce com o volume de reservas e, sob concorrência, duas gravações simultâneas podem se sobrescrever (o repositório não usa trava). |
| Operações e proporção | `GET /laboratorios/` **60 %** (peso 6), `POST /reservas/` **30 %** (peso 3), `GET /reservas/[id]` **10 %** (peso 1). Pausa de 1 a 3 s. |
| Justificativa da proporção | Antes de reservar, o usuário consulta a lista de laboratórios (e volta a ela depois), então a listagem domina. A reserva é a operação crítica que grava no arquivo. A consulta da própria reserva representa o acompanhamento ("foi registrada?"). Quem ainda não reservou e sorteia "acompanhar" volta para a listagem. |
| Verificações de conteúdo | Listagem: 200, lista com `id`, `nome`, `capacidade` e `status`, contendo os 5 laboratórios da carga. Reserva: 201, `id` preenchido, `status` = pendente e os mesmos laboratório, solicitante, data e horários enviados; qualquer outro status (inclusive 422) é falha, pois os dados gerados são sempre válidos. Acompanhamento: 200 e a mesma reserva; **404 para uma reserva que recebeu 201 = "reserva perdida"**. |
| Massa de dados | No início de cada execução, a própria execução cria pela API 5 laboratórios "Lab Desempenho N" (ou reaproveita, no caso da recuperação). Cada usuário virtual é um solicitante diferente e usa o seu laboratório em **datas futuras próprias** (hoje + 1 + (nº // 5) × 50 dias), um horário de 1 h por pedido (07:00 a 21:00). Nenhuma dupla laboratório/data/horário se repete, então não há conflito de horário. |
| Perfis | **Carga** 30 u (r=3) 90 s; **Estresse 1** 60 u (r=6) 90 s; **Estresse 2** 120 u (r=12) 90 s; **Recuperação** 30 u (r=3) 90 s. `--stop-timeout 10s`. |
| Estado | Cópia nova dos JSON (vazios, como estão versionados) antes de carga, estresse 1 e estresse 2. A recuperação roda logo depois do estresse 2, **no mesmo servidor e com o mesmo arquivo** (reiniciar com cópia nova apagaria justamente o estado deixado pelo estresse). |
| Repetições | 3 de cada patamar (`reservas_<fase>_r1..r3`). |
| Metas próprias (carga de 30 usuários) | **p95 `GET /laboratorios/` ≤ 300 ms**; **p95 `POST /reservas/` ≤ 800 ms**; **p95 geral ≤ 500 ms**; **falhas técnicas ≤ 0,5 %**; **nenhuma reserva perdida** (201 recebidos = reservas novas no arquivo). |
| Justificativa das metas | 30 usuários: o campus tem algumas centenas de docentes, mas quem reserva laboratório no início do semestre são os professores das disciplinas práticas e a coordenação; 30 pessoas agindo ao mesmo tempo é um pico plausível, e 60 e 120 (2x e 4x) servem de estresse. A listagem é uma tela de consulta, que deve parecer imediata (≤ 300 ms fica bem abaixo do limite de ~1 s em que o usuário perde o fluxo). A reserva é uma confirmação que grava dados, e o usuário aceita esperar um pouco mais (≤ 800 ms). As falhas são mais rígidas que nos pacotes (0,5 %) porque uma reserva que falha ou some leva a aula para outro horário ou a dois professores no mesmo laboratório. Por isso **perda de reserva tem tolerância zero**. |
| Meta de recuperação | Com 30 usuários depois do estresse 2: voltar a p95 geral ≤ 500 ms e falhas ≤ 0,5 % (janela de 10 s) em até **60 s**. É mais folgado que o Pacote B porque aqui o estado (tamanho do arquivo) permanece. |
| Limitações previstas | Persistência em arquivo JSON, sem banco e sem trava; servidor sem `--workers`; uma máquina só (servidor e Locust disputam CPU); dados vazios no início de cada execução (o arquivo cresce durante a execução, então o volume não é constante). |

---

## 2. Ambiente

Detalhes em `resultados/ambiente.txt`.

| Item | Valor |
|---|---|
| Processador / memória | Intel Core i7-1255U (10 núcleos / 12 threads), 15,7 GB de RAM (notebook Lenovo) |
| Sistema operacional | Windows 11 Pro 10.0.26200, 64 bits |
| Python | 3.11.9 (ambiente virtual próprio `Testes de Desempenho\.venv`) |
| Ferramenta | Locust 2.48.0 (1 processo, sem workers) |
| Sistemas | Pacote A: Flask 3.1.3 (servidor de desenvolvimento, memória). Pacote B: `ThreadingHTTPServer` da biblioteca padrão (memória). Projeto anterior: FastAPI 0.165.1 + Uvicorn 0.55.0 (JSON). |
| Servidor e gerador de carga na mesma máquina? | **Sim** (loopback 127.0.0.1). Os números valem para esta máquina e servem para comparar patamares, não para estimar a capacidade real de produção. |
