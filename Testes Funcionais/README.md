# Testes Funcionais (Trabalho 2)

Atividade da disciplina **Engenharia de Software III**: verificar, **pela interface web
e como um usuário faria**, se o sistema cumpre suas regras de negócio. Um robô
(Selenium) abre o Chrome, preenche campos, clica e confere o resultado na tela.

## Equipe

| Nome | Matrícula | Partes |
|---|---|---|
| Guilherme Alves Barbosa | 2025111TADS0010 | Pacote A, Pacote B, projeto anterior e relatório |
| Matheus Ylan Araújo Moraes | 2025111TADS0039 | Pacote A, Pacote B, projeto anterior e relatório |

## Estrutura

```
Testes Funcionais/
├── README.md                     este arquivo
├── requirements.txt              bibliotecas dos testes (Pacotes A e B)
├── pacote-A/                     Sabor Express + Matrícula Acadêmica (http://localhost:5000)
│   ├── sistema/app.py            sistema-alvo fornecido pelo professor (não alterado)
│   ├── exemplo/                  exemplo resolvido: fluxo de pedido (5 testes)
│   └── desafio/                  Desafio A: portal de matrícula (13 casos, 16 testes)
│       └── mutacao/              ensaio com defeitos propositais (qualidade dos testes)
├── pacote-B/                     Biblioteca + Minicursos (http://127.0.0.1:8000)
│   ├── app.py, web/              sistema-alvo fornecido pelo professor (não alterado)
│   ├── README.md                 instruções do kit do professor
│   ├── desempenho/, java/        materiais do kit (fora do escopo dos testes funcionais)
│   └── funcionais/
│       ├── conftest.py           fixtures: driver, reset e preparação pela API
│       ├── test_login.py         exemplo resolvido: login válido e inválido (2 testes)
│       ├── test_inscricoes.py    Desafio B: inscrições em minicursos (12 testes)
│       ├── pages/                Page Object da tela de inscrições
│       ├── apoio_api.py          preparação de dados pela API
│       └── casos_de_teste.csv    matriz de casos do Desafio B
├── projeto-anterior/             Sistema de Reserva de Laboratórios (FastAPI)
│   └── Sistema-Reserva-Laboratorio/
│       ├── app/, web/, data/     sistema e interface web mínima
│       ├── tests/                14 testes HTTP originais da API
│       └── tests_ui/             8 testes Selenium, Page Objects e matriz CSV
└── resultados/                   relatórios HTML/XML e registro das 3 execuções de cada parte
    ├── versoes_utilizadas.txt
    ├── pacote-A/
    ├── pacote-B/
    └── projeto-anterior/
```

No Pacote B, o exemplo (`test_login.py`) e o desafio (`test_inscricoes.py`) ficam juntos
em `funcionais/` porque foi mantida a estrutura do kit do professor, em que o
`conftest.py` dessa pasta é compartilhado pelos dois.

## Ambiente e versões

Versões usadas nas rodadas oficiais (ver [`resultados/versoes_utilizadas.txt`](resultados/versoes_utilizadas.txt)
e os registros de cada parte):

| Item | Versão |
|---|---|
| Sistema operacional | Windows 11 (10.0.26200) |
| Python | 3.11.9 |
| Selenium | 4.52.0 |
| pytest | 9.2.0 |
| pytest-html | 4.2.0 |
| Chrome / ChromeDriver (Pacote A) | Chrome 157.0.8103.52; driver resolvido pelo Selenium Manager (versão não registrada) |
| Chrome / ChromeDriver (Pacote B) | Chrome em modo headless; ChromeDriver 157.0.8103.78 |
| Chrome / ChromeDriver (projeto anterior) | Chrome 158.0.8127.37 (headless); ChromeDriver local 157.0.8103.78 via `SE_CHROMEDRIVER` |

## Instalação (uma vez)

Requisitos: Python 3.11+ e Google Chrome. Na primeira execução, o Selenium Manager
baixa o driver do Chrome sozinho (precisa de internet nessa primeira vez).

```powershell
cd "Testes Funcionais"
python -m venv .venv
.venv\Scripts\Activate.ps1           # Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
```

O projeto anterior tem dependências próprias (FastAPI, Uvicorn, HTTPX). Com o mesmo
`.venv` ativado:

```powershell
python -m pip install -r projeto-anterior/Sistema-Reserva-Laboratorio/requirements.txt
```

**Rede do laboratório:** ela bloqueia o download do driver (`googlechromelabs.github.io`).
Depois que o driver tiver sido baixado uma vez, rode os testes com:

```powershell
$env:SE_OFFLINE="true"
```

## Como rodar

Avisos que valem para todas as partes:

- Use **dois terminais**: um para o sistema e outro para os testes, ambos com o `.venv`
  ativado. Sistema e testes no mesmo terminal travam a execução.
- Rode sempre **em sequência** (sem `-n`/xdist). O estado dos sistemas é compartilhado e
  cada teste o reinicia antes de agir.
- Para rodar sem abrir a janela do Chrome nos Pacotes A e B: `$env:HEADLESS="1"`.

### Pacote A

**Terminal 1** (sistema):

```powershell
cd "Testes Funcionais/pacote-A/sistema"
python app.py                      # http://localhost:5000
```

**Terminal 2** (testes):

```powershell
# Exemplo resolvido (fluxo de pedido da lanchonete)
cd "Testes Funcionais/pacote-A/exemplo"
pytest -v --html=../../resultados/pacote-A/exemplo.html --self-contained-html

# Desafio A (portal de matrícula); trocar N por 1, 2 e 3
cd "../desafio"
pytest -v --html=../../resultados/pacote-A/desafio_execucaoN.html --self-contained-html
```

Detalhes: [`pacote-A/desafio/README.md`](pacote-A/desafio/README.md) e
[`pacote-A/desafio/mutacao/README.md`](pacote-A/desafio/mutacao/README.md) (ensaio com defeitos propositais).

### Pacote B

**Terminal 1** (sistema):

```powershell
cd "Testes Funcionais/pacote-B"
python app.py                      # http://127.0.0.1:8000
```

**Terminal 2** (testes), também na pasta `pacote-B`:

```powershell
cd "Testes Funcionais/pacote-B"

# Exemplo resolvido (login)
python -m pytest funcionais/test_login.py -v --html=../resultados/pacote-B/exemplo_login.html --self-contained-html --junitxml=../resultados/pacote-B/resultado_login.xml

# Desafio B (inscrições em minicursos); trocar N por 1, 2 e 3
python -m pytest funcionais/test_inscricoes.py -v --html=../resultados/pacote-B/desafio_execucaoN.html --self-contained-html --junitxml=../resultados/pacote-B/desafio_execucaoN.xml
```

Variáveis opcionais do `funcionais/conftest.py`: `BASE_URL_INSCRICOES` (padrão
`http://127.0.0.1:8000`), `CHROMEDRIVER` (driver local) e `CHROME_BINARY`.

### Projeto anterior (Sistema de Reserva de Laboratórios)

O passo a passo completo está em
[`projeto-anterior/Sistema-Reserva-Laboratorio/README.md`](projeto-anterior/Sistema-Reserva-Laboratorio/README.md). Resumo:

- **Suíte de interface (`tests_ui/`)**: não precisa de terminal separado para o sistema.
  Cada caso sobe o próprio Uvicorn numa porta livre, com cópias dos JSON numa pasta
  temporária. Na pasta `Sistema-Reserva-Laboratorio`:
  `python -m pytest tests_ui -v`. O Chrome abre em modo headless por padrão
  (`HEADLESS=0` mostra a janela).
- **Testes HTTP originais (`tests/`)**: o `setup_function` apaga o conteúdo de
  `data/laboratorios.json` e `data/reservas.json`. Rode-os sempre numa **cópia** da pasta
  do projeto, como mostra o README do projeto.

## Resultados

Todos os números abaixo vêm dos relatórios em `resultados/`.

| Parte | Execuções | Aprovados | Relatórios | Registro |
|---|---|---|---|---|
| Pacote A, exemplo | 1 | 5/5 | [exemplo.html](resultados/pacote-A/exemplo.html) | [registro](resultados/pacote-A/registro_execucoes.md) |
| Pacote A, desafio | 3 × 16 | 48/48 | [1](resultados/pacote-A/desafio_execucao1.html) · [2](resultados/pacote-A/desafio_execucao2.html) · [3](resultados/pacote-A/desafio_execucao3.html) | [registro](resultados/pacote-A/registro_execucoes.md) |
| Pacote B, exemplo | 1 | 2/2 | [exemplo_login.html](resultados/pacote-B/exemplo_login.html) · [XML](resultados/pacote-B/resultado_login.xml) | [registro](resultados/pacote-B/registro_execucoes.md) |
| Pacote B, desafio | 3 × 12 | 36/36 | [1](resultados/pacote-B/desafio_execucao1.html) · [2](resultados/pacote-B/desafio_execucao2.html) · [3](resultados/pacote-B/desafio_execucao3.html) | [registro](resultados/pacote-B/registro_execucoes.md) |
| Projeto anterior, UI | 3 × 8 | 24/24 | [1](resultados/projeto-anterior/ui_execucao1.html) · [2](resultados/projeto-anterior/ui_execucao2.html) · [3](resultados/projeto-anterior/ui_execucao3.html) | [registro](resultados/projeto-anterior/registro_execucoes.md) |
| Projeto anterior, API | 3 × 14 | 42/42 | [1](resultados/projeto-anterior/api_execucao1.html) · [2](resultados/projeto-anterior/api_execucao2.html) · [3](resultados/projeto-anterior/api_execucao3.html) | [registro](resultados/projeto-anterior/registro_execucoes.md) |

## Entrega

Na raiz de `Testes Funcionais/`:

- `relatorio.pdf`: TODO: adicionar relatorio.pdf e slides.pdf
- `slides.pdf`: TODO: adicionar relatorio.pdf e slides.pdf
