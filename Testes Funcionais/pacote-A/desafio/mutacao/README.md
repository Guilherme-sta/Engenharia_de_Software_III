# Ensaio com defeitos propositais (Desafio A)

Objetivo: mostrar que a suíte do Desafio A **detecta defeitos reais**. Rodamos os mesmos
testes contra uma cópia do sistema com dois defeitos inseridos de propósito. Se os testes
são bons, os casos que cobrem essas regras precisam falhar.

O sistema do professor (`pacote-A/sistema/app.py`) **não é alterado**: o script grava uma
cópia modificada, `app_mutante.py`, nesta pasta. Essa cópia está no `.gitignore`.

## Defeitos inseridos

| Defeito | Trecho original (`sistema/app.py`) | Trecho no mutante | Regra afetada |
|---|---|---|---|
| D1. Limite aceita 6 disciplinas | `if len(codigos) > MAX_DISCIPLINAS:` | `if len(codigos) > MAX_DISCIPLINAS + 1:` | R3 Quantidade |
| D2. Vaga não é descontada | `DISCIPLINAS[c]["vagas"] -= 1` | `pass` | R5 Vagas / R7 Sucesso |

O script usa substituição de texto exata. Se algum trecho não aparecer exatamente uma vez
no `app.py`, ele para com uma mensagem de erro e não grava o mutante.

## Passo a passo

Pare o sistema original antes: o mutante usa a mesma porta (5000).

**Terminal 1** (gerar e subir o mutante):

```powershell
cd "Testes Funcionais/pacote-A/desafio/mutacao"
python gerar_mutante.py
python app_mutante.py              # http://localhost:5000
```

**Terminal 2** (rodar a suíte do desafio sem nenhuma alteração):

```powershell
cd "Testes Funcionais/pacote-A/desafio"
pytest -v --html=../../resultados/pacote-A/desafio_mutacao.html --self-contained-html
```

## Resultado esperado

| Teste | Esperado | Motivo |
|---|---|---|
| `test_ct04_a_ct07_quantidade_de_disciplinas[6-disciplinas]` (CT07) | falha | D1: a matrícula com 6 disciplinas é aceita |
| `test_ct09_vagas_esgotadas` (CT09) | falha | D2: a preparação não consegue lotar MOB, então a matrícula passa |
| `test_ct10_vaga_esgotada_nao_desconta_as_outras` (CT10) | falha | D2: mesma causa do CT09 |
| `test_ct12_sucesso_com_comprovante_e_vagas_descontadas` (CT12) | falha | D2: as vagas de ES3 e BD2 continuam 40 |
| Demais testes | passam | não dependem dessas regras |

## Evidências

- Relatório: `resultados/pacote-A/desafio_mutacao.html` (gerado pelo comando acima).
- Prints de falha: o `conftest.py` do desafio salva um PNG por teste que falhou em
  `evidencias/`, relativo à pasta onde o pytest foi executado, ou seja,
  `pacote-A/desafio/evidencias/<nome do teste>.png`.

TODO: rodar o ensaio e versionar o relatório e os prints.

Ao terminar, pare o mutante (Ctrl+C no terminal 1) e suba de novo o sistema original
antes de qualquer execução oficial.
