# Testes de Desempenho (Trabalho 1)

Atividade da disciplina **Engenharia de Software III**: medir como um sistema se comporta com
muitos usuários ao mesmo tempo. Usamos **carga** (atende à meta?), **estresse** (até onde aguenta?),
**pico** (salto brusco) e **recuperação** (volta ao normal?). Ferramenta: **Locust** (Python).
Enunciado: *Guia do Aluno*, seções "Trabalho 1 – Testes de desempenho" e "Entrega e apresentação".

> O Trabalho 1 fica **nesta pasta**. A pasta `Testes Funcionais/pacote-B/desempenho/` é uma sobra do
> kit do professor copiada junto com o Pacote B no Trabalho 2. Ela foi mantida como está e **não**
> faz parte desta entrega.

## Equipe

| Nome | Matrícula |
|---|---|
| Guilherme Alves Barbosa | 2025111TADS0010 |
| Matheus Ylan Araújo Moraes | 2025111TADS0039 |

## Estrutura

```
Testes de Desempenho/
├── README.md                    este arquivo
├── requirements.txt             flask, locust, fastapi, uvicorn, pydantic, httpx, matplotlib
├── plano_de_desempenho.md       plano (escrito ANTES das execuções)
├── executar_bateria.py          roda as baterias: sistema em 2º plano, reset, 1 execução por vez
├── comum/
│   ├── criterio_parada.py       critério de interrupção do guia (falhas > 20 % ou p95 > 2 s por 10 s)
│   └── diagnostico_localhost.py por que o Pacote A usa 127.0.0.1 (ver "Observações")
├── pacote-A/
│   ├── sistema/app.py           sistema do kit (Sabor Express + Matrícula), sem alteração
│   ├── exemplo/locustfile.py    exemplo resolvido do professor (Semana do Cliente), sem alteração
│   └── desafio/locustfile_matricula.py   Desafio A: abertura da matrícula
├── pacote-B/
│   ├── app.py, web/             sistema do kit (Biblioteca + Minicursos), sem alteração
│   ├── exemplo/locustfile.py    exemplo resolvido do professor (catálogo), sem alteração
│   └── desafio/desafio_locust.py         Desafio B: consulta de minicursos
├── projeto-anterior/
│   ├── locustfile_reservas.py   Sistema de Reserva de Laboratórios (listar, reservar, acompanhar)
│   └── subir_servidor.ps1       sobe o Uvicorn numa CÓPIA dos JSON (os originais não mudam)
└── resultados/
    ├── ambiente.txt             máquina, sistema, versões, persistência
    ├── pacote-A/ pacote-B/ projeto-anterior/   HTML + CSV + log + JSON de cada execução
    ├── execucoes.jsonl          início, fim, duração e comando de cada execução
    ├── registro_execucoes.md    uma linha por execução
    ├── registro_resultados.csv  formato do Modelo_Registro_Resultados_Desempenho.csv
    ├── tabelas_resumo.md        médias das 3 repetições, degradação por endpoint, recuperação
    ├── RESUMO_PARA_RELATORIO.md base do relatório (medido x interpretação)
    ├── graficos/                p95, req/s e falhas por patamar; usuários × p95 no estresse
    ├── consolidar_resultados.py gera registros e tabelas a partir dos CSV
    └── gerar_graficos.py        gera os gráficos a partir dos CSV
```

O sistema do projeto anterior **não é copiado**: o teste usa o código que já está em
`Testes Funcionais/projeto-anterior/Sistema-Reserva-Laboratorio/`, sem alterar nada.

## Ambiente e versões

| Item | Versão / valor |
|---|---|
| Máquina | Notebook Lenovo, Intel Core i7-1255U (10 núcleos / 12 threads), 15,7 GB RAM |
| Sistema operacional | Windows 11 Pro 10.0.26200 (64 bits) |
| Python | 3.11.9 |
| Locust | 2.48.0 |
| Flask (Pacote A) | 3.1.3 |
| FastAPI / Uvicorn / Pydantic (projeto anterior) | 0.165.1 / 0.55.0 / 2.14.4 |
| Matplotlib | 3.11.2 |

Detalhes e persistência de cada sistema em [`resultados/ambiente.txt`](resultados/ambiente.txt).
Servidor e Locust rodam na mesma máquina.

## Instalação

Na pasta `Testes de Desempenho` (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"   # deve apontar para ...\Testes de Desempenho\.venv\...
python -m pip install -r requirements.txt
```

## Como rodar

Sempre **dois terminais** com o `.venv` ativado, a partir da pasta `Testes de Desempenho`:
**Terminal 1 = sistema**; **Terminal 2 = Locust**. Zere o sistema antes de **cada** execução e rode
uma execução por vez. Troque `_r1` por `_r2`, `_r3` nas repetições.

> Só aponte o Locust para `127.0.0.1`. Teste de carga em site de terceiros zera o trabalho.

### Pacote A (exemplo e Desafio A) – `http://127.0.0.1:5000`

```powershell
# Terminal 1
cd pacote-A\sistema; python app.py

# Terminal 2 – zerar antes de cada execução
Invoke-RestMethod -Method Post http://127.0.0.1:5000/api/admin/reset

# Exemplo resolvido (Semana do Cliente): carga e estresse
$env:TIPO_TESTE="carga"
python -m locust -f pacote-A\exemplo\locustfile.py,comum\criterio_parada.py --host http://127.0.0.1:5000 `
  --headless --only-summary --stop-timeout 10s --csv-full-history `
  --csv resultados\pacote-A\exemplo_carga --html resultados\pacote-A\exemplo_carga.html
# (repita com $env:TIPO_TESTE="estresse" e nomes exemplo_estresse)

# Desafio A: TIPO_TESTE = carga | pico | estresse
$env:TIPO_TESTE="carga"
python -m locust -f pacote-A\desafio\locustfile_matricula.py --host http://127.0.0.1:5000 `
  --headless --only-summary --stop-timeout 15s --csv-full-history `
  --csv resultados\pacote-A\desafio_carga_r1 --html resultados\pacote-A\desafio_carga_r1.html
```

Ao final, o Desafio A imprime e grava em `<execução>_integridade.json` os totais de 201/409/422,
a verificação de vagas negativas e a avaliação das metas.

### Pacote B (exemplo e Desafio B) – `http://127.0.0.1:8000`

```powershell
# Terminal 1
cd pacote-B; python app.py

# Terminal 2 – zerar antes de cada execução (zera as inscrições, conforme o README do kit)
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/reset

# Exemplo resolvido (catálogo), comando do guia
python -m locust -f pacote-B\exemplo\locustfile.py,comum\criterio_parada.py --host http://127.0.0.1:8000 `
  --headless --only-summary -u 20 -r 2 -t 90s --stop-timeout 5s --csv-full-history `
  --csv resultados\pacote-B\exemplo_carga20_r1 --html resultados\pacote-B\exemplo_carga20_r1.html

# Desafio B: uma fase por execução (u / r / t)
#   verif1 1/1/15s · ref5 5/1/90s · carga20 20/2/90s · estresse50 50/5/90s · estresse100 100/10/90s · recuperacao20 20/2/90s
python -m locust -f pacote-B\desafio\desafio_locust.py --host http://127.0.0.1:8000 `
  --headless --only-summary -u 20 -r 2 -t 90s --stop-timeout 5s --csv-full-history `
  --csv resultados\pacote-B\desafio_carga20_r1 --html resultados\pacote-B\desafio_carga20_r1.html
```

A recuperação deve ser rodada **logo depois** do estresse 2, sem reiniciar o servidor.

### Projeto anterior – `http://127.0.0.1:8001`

```powershell
# Terminal 1 – cópia nova dos JSON a cada execução (Ctrl+C e rode de novo)
.\projeto-anterior\subir_servidor.ps1

# Terminal 2: fases carga30 30/3 · estresse60 60/6 · estresse120 120/12 · recuperacao30 30/3 (90 s)
python -m locust -f projeto-anterior\locustfile_reservas.py --host http://127.0.0.1:8001 `
  --headless --only-summary -u 30 -r 3 -t 90s --stop-timeout 10s --csv-full-history `
  --csv resultados\projeto-anterior\reservas_carga30_r1 --html resultados\projeto-anterior\reservas_carga30_r1.html
```

A recuperação roda logo depois do estresse 2, **no mesmo servidor**: não reinicie o servidor entre as duas.

### Tudo de uma vez (o que foi usado na entrega)

`executar_bateria.py` faz o mesmo que os comandos acima: sobe o sistema em segundo plano, zera,
roda uma execução por vez e anota os tempos em `resultados/execucoes.jsonl`.

```powershell
python executar_bateria.py exemplo-A
python executar_bateria.py desafio-A      # 3 x (carga, pico, estresse)
python executar_bateria.py desafio-A-completo   # 3 x (carga, pico) sem interrupção (CRITERIO_PARADA=0) + CPU/memória a cada 1 s
python executar_bateria.py exemplo-B
python executar_bateria.py desafio-B      # 3 x 6 fases
python executar_bateria.py projeto        # 3 x 4 fases
python resultados\consolidar_resultados.py
python resultados\gerar_graficos.py
```

## Resultados

Análise completa em [`resultados/RESUMO_PARA_RELATORIO.md`](resultados/RESUMO_PARA_RELATORIO.md).
Médias das repetições (mín.–máx.); p95 em ms. Linha a linha em
[`resultados/registro_execucoes.md`](resultados/registro_execucoes.md).

| Parte | Patamar | p95 geral | req/s | % falhas | Meta | Resultado | Relatório |
|---|---|---|---|---|---|---|---|
| Exemplo A | carga 50 u | 81 | 23,1 | 0,00 | p95 ≤ 500, relatório ≤ 2000 | atende | [HTML](resultados/pacote-A/exemplo_carga.html) |
| Exemplo A | estresse até 250 u | 63 (relatório 14000) | 60,7 | 0,00 | idem | não atende: relatório de vendas é o gargalo | [HTML](resultados/pacote-A/exemplo_estresse.html) |
| Desafio A | **carga 100 alunos, 2 min completos** | 10000 (10000–10000) | 24,6 | 8,62 (`HTTP 0`) | p95 ≤ 800, comprovante ≤ 1500, erros < 1 % | **não atende ×3** (comprovante chega ao timeout de 10 s) | [HTML](resultados/pacote-A/desafio_carga_completa_r1.html) |
| Desafio A | pico 0→200→20, completo | 2600 (1400–3400) | 40,1 | 1,15 | idem | não atende ×3; **volta às metas 30–36 s após a descida** | [HTML](resultados/pacote-A/desafio_pico_completo_r1.html) |
| Desafio A | carga / pico originais | 2700 / 2100 | 28,6 / 50,9 | 0,00 / 0,25 | idem | não atende ×3 (interrompidas pelo critério; mantidas) | [HTML](resultados/pacote-A/desafio_carga_r1.html) |
| Desafio A | estresse +50/30 s | 1600 (1400–1800) | 26,6 | 0,00 | idem | não atende ×3: comprovante passa de 1,5 s com 100 alunos | [HTML](resultados/pacote-A/desafio_estresse_r2.html) |
| Exemplo B | carga 20 u | 47 | 42,4 | 0,00 (0 × 503) | p95 ≤ 500, falhas ≤ 1 % | atende | [HTML](resultados/pacote-B/exemplo_carga20_r1.html) |
| Desafio B | carga nominal 20 u | 46 (45–47) | 42,7 | 0,00 | p95 ≤ 500, falhas ≤ 1 % | atende ×3 | [HTML](resultados/pacote-B/desafio_carga20_r1.html) |
| Desafio B | estresse 1 50 u | 83 (81–85) | 103,8 | 0,01 | idem | atende ×3 | [HTML](resultados/pacote-B/desafio_estresse50_r1.html) |
| Desafio B | estresse 2 100 u | 157 (150–170) | 151,4 | 24,72 (503) | idem | **1º patamar que viola** (interrompida) | [HTML](resultados/pacote-B/desafio_estresse100_r1.html) |
| Desafio B | recuperação 20 u | 47 (46–48) | 42,5 | 0,00 | voltar em ≤ 30 s | recuperou já na 1ª janela | [HTML](resultados/pacote-B/desafio_recuperacao20_r1.html) |
| Projeto | carga 30 u | 45 (44–46) | 14,1 | 2,13 | p95 ≤ 500, falhas ≤ 0,5 %, 0 perdidas | não atende ×3: 500 + 28–31 reservas perdidas | [HTML](resultados/projeto-anterior/reservas_carga30_r1.html) |
| Projeto | estresse 2 120 u | 180 (160–200) | 55,8 | 7,06 | idem | não atende ×3 | [HTML](resultados/projeto-anterior/reservas_estresse120_r1.html) |
| Projeto | recuperação 30 u | 113 (110–120) | 14,2 | 3,00 | voltar em ≤ 60 s | não recuperou (falhas continuam) | [HTML](resultados/projeto-anterior/reservas_recuperacao30_r1.html) |

Integridade: nenhuma vaga negativa nas 9 execuções do Desafio A (vagas consumidas = matrículas 201).
No projeto anterior, a persistência em JSON sem trava gerou `JSONDecodeError` (HTTP 500) e reservas
confirmadas que não foram gravadas ([evidência](resultados/projeto-anterior/causa_http500.txt)).

## Observações

- **127.0.0.1 em vez de localhost no Pacote A.** Nesta máquina `localhost` resolve primeiro para IPv6
  (`::1`), o Flask só escuta IPv4 e fecha a conexão a cada resposta: toda requisição a `localhost`
  levava ~2,1 s a mais ([`diagnostico_localhost.txt`](resultados/diagnostico_localhost.txt)).
- **Critério de interrupção** do guia (`comum/criterio_parada.py`) aplicado por padrão; o motivo de cada
  interrupção fica em `<execução>_criterio.json`. Com `CRITERIO_PARADA=0` ele só registra quando a condição
  seria atingida e deixa o teste seguir: usado para refazer a carga (2 min completos) e o pico (até a
  descida para 20) do Desafio A, porque no guia o critério está na seção do Desafio B. As execuções
  originais, interrompidas, foram mantidas.
- **CPU e memória** da máquina (psutil, 1 amostra/s) ficam em `<execução>_recursos.csv` nas execuções
  refeitas do Desafio A; os picos estão em `resultados/registro_execucoes.md`.
- `--csv-full-history` é usado em todas as execuções: só com ele o `_stats_history.csv` traz o p95 da janela
  de 10 s e uma linha por endpoint.
- Não versionamos `.venv/`, `__pycache__/` nem `.pytest_cache/`.
