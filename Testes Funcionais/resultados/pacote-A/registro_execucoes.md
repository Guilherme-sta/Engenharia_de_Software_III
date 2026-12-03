# Registro das execuções do Pacote A

O guia exige **executar a suíte completa 3 vezes** e registrar se algum teste oscilou
(passou numa rodada e falhou em outra).

Ambiente: Windows 11 (10.0.26200) · Python 3.11.9 · Chrome 157.0.8103.52 · Selenium 4.52.0 · pytest 9.2.0
(ver `../versoes_utilizadas.txt`)

Os horários das execuções com relatório foram tirados dos próprios HTML: cada um mostra o
horário de término ("Report generated on ...") e a duração ("N tests took ..."). O horário
de início aproximado é término menos duração.

## Exemplo resolvido (fluxo de pedido)

Comando (a partir de `pacote-A/exemplo`):
```bash
pytest -v --html=../../resultados/pacote-A/exemplo.html --self-contained-html
```

| Execução | Data/hora | Aprovados | Falhos | Relatório |
|---|---|---|---|---|
| Original | 16/11/2026 ~09:52 | 2/5 | 3 (CT01, CT02, CT04) | (saída do terminal) |
| Após ajustes | 16/11/2026 ~10:31 (término 10:31:33, duração 30 s) | 5/5 | 0 | exemplo.html |

**O que aconteceu na execução original:** todos os testes que escolhem uma opção na lista
de pagamento (`<select>`) falharam por tempo esgotado (`TimeoutException`). CT03 e CT05,
que não usam a lista, passaram.

**Ajustes feitos no exemplo:**

1. **`CarrinhoPage.finalizar()`** (`pacote-A/exemplo/pages/carrinho_page.py`): no Chrome 157
   para Windows, o `Select.select_by_value()` deixava a lista nativa aberta, e o clique
   seguinte em "Finalizar pedido" só fechava a lista, sem enviar o formulário. A opção
   passou a ser escolhida digitando o nome dela (`send_keys`), e o teste espera a troca de
   página antes de seguir.
2. **`conftest.py`** (`pacote-A/exemplo/conftest.py`): o Chrome passou a abrir com o
   gerenciador de senhas, o alerta de senha vazada e o autopreenchimento desligados. Essas
   janelas do próprio Chrome roubavam o foco do teste (teclas e cliques iam para a janela,
   não para a página); a causa foi observada no exemplo, que usa a senha "123456". O mesmo
   ajuste foi copiado para `pacote-A/desafio/conftest.py`.

Os PNG em `pacote-A/exemplo/evidencias/` são prints automáticos de falha, gerados pelo
`conftest.py` nas tentativas feitas antes desses ajustes. A execução registrada em
`exemplo.html` passou 5/5 e não gerou prints.

## Desafio A (portal de matrícula)

Comandos (a partir de `pacote-A/desafio`):
```bash
pytest -v --html=../../resultados/pacote-A/desafio_execucao1.html --self-contained-html
pytest -v --html=../../resultados/pacote-A/desafio_execucao2.html --self-contained-html
pytest -v --html=../../resultados/pacote-A/desafio_execucao3.html --self-contained-html
```

| Execução | Data/hora (início aprox.) | Aprovados | Falhos | Tempo | Relatório |
|---|---|---|---|---|---|
| Preliminar | 16/11/2026 ~09:55 | 15/16 | 1 (erro) | 152,90 s | (saída do terminal) |
| 1 | 16/11/2026 ~10:04 (término 10:06:48, duração 2:26) | 16/16 | 0 | 145,76 s | desafio_execucao1.html |
| 2 | 16/11/2026 ~10:08 (término 10:10:31, duração 2:35) | 16/16 | 0 | 154,61 s | desafio_execucao2.html |
| 3 | 16/11/2026 ~10:11 (término 10:13:08, duração 2:36) | 16/16 | 0 | 155,65 s | desafio_execucao3.html |
| 4 (confirmação pós-ajuste, não oficial) | 16/11/2026 ~10:34 (término 10:37:16, duração 2:46) | 16/16 | 0 | 166,11 s | desafio_execucao4_pos_ajuste.html |

Tempo médio das execuções oficiais (1 a 3): **152,0 s**.

A execução 4 foi feita depois do ajuste do `conftest.py` (janelas de senha do Chrome),
só para confirmar que o desafio continuava passando. Ela **não entra na contagem oficial**
de 3 execuções nem na média acima.

**Algum teste oscilou?** Sim, somente na execução preliminar.
- **Teste:** `test_ct04_a_ct07_quantidade_de_disciplinas[5-disciplinas]`, com erro na
  preparação (login, fixture `oferta`).
- **Erro:** `WebDriverException: unknown error: Node with given id does not belong to the document`.
- **Causa provável:** condição de corrida no ChromeDriver. A espera `EC.staleness_of`
  consultou o botão antigo no instante exato da troca de página e recebeu um erro genérico
  em vez de `StaleElementReferenceException`. Não é defeito do sistema: o mesmo login
  funcionou nos outros 15 testes.
- **Correção:** espera personalizada `pagina_trocou()` em `pages/matricula_pages.py`, que
  também trata esse erro como "a página já trocou". Depois dela, as 3 execuções oficiais
  passaram 16/16, sem oscilação.

## Problemas de ambiente encontrados

| Problema | Sintoma | Solução |
|---|---|---|
| A rede do laboratório bloqueia `googlechromelabs.github.io` | `NoSuchDriverException` com `os error 10060`; os 5 testes do exemplo deram ERROR | O driver foi baixado uma vez e, depois, os testes rodaram com `$env:SE_OFFLINE="true"` |
| Sistema e testes no mesmo terminal | O teste travou esperando o servidor | Sistema no terminal 1 e testes no terminal 2 |

Defeitos encontrados: ver a seção "Observações" em `pacote-A/desafio/README.md`.
