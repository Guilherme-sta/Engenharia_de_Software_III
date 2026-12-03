<#
Sobe o Sistema de Reserva de Laboratórios (FastAPI + Uvicorn) para os testes de desempenho,
SEM alterar os arquivos JSON versionados do projeto.

O que faz:
  1. cria uma pasta temporária nova (uma por execução);
  2. copia data\laboratorios.json e data\reservas.json do projeto para <temp>\data\;
  3. entra nessa pasta e sobe "uvicorn app.main:app --app-dir <projeto>" na porta 8001.

Como os repositórios do projeto abrem "data/*.json" relativo ao diretório de trabalho,
todas as gravações feitas durante a carga caem na cópia, nunca no repositório.

Uso (Terminal 1, a partir da pasta "Testes de Desempenho"):
    .\projeto-anterior\subir_servidor.ps1            # porta 8001
    .\projeto-anterior\subir_servidor.ps1 -Porta 8002
Pare com Ctrl+C. Rode o script de novo antes de cada execução (cópia nova dos JSON).
#>
param(
    [int]$Porta = 8001,
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"
$raizDesempenho = Split-Path -Parent $PSScriptRoot
$projeto = Resolve-Path (Join-Path $raizDesempenho "..\Testes Funcionais\projeto-anterior\Sistema-Reserva-Laboratorio")

if (-not $Python) { $Python = Join-Path $raizDesempenho ".venv\Scripts\python.exe" }
if (-not (Test-Path $Python)) { throw "Python do ambiente virtual não encontrado: $Python" }

$carimbo = Get-Date -Format "yyyyMMdd-HHmmss-fff"
$trabalho = Join-Path $env:TEMP "reserva-desempenho-$carimbo"
New-Item -ItemType Directory -Force (Join-Path $trabalho "data") | Out-Null
Copy-Item (Join-Path $projeto "data\laboratorios.json") (Join-Path $trabalho "data\laboratorios.json")
Copy-Item (Join-Path $projeto "data\reservas.json") (Join-Path $trabalho "data\reservas.json")

Write-Host "Projeto (somente leitura): $projeto"
Write-Host "Cópia dos JSON (diretório de trabalho): $trabalho"
Write-Host "Servidor: http://127.0.0.1:$Porta"

Set-Location $trabalho
& $Python -m uvicorn app.main:app --app-dir "$projeto" --host 127.0.0.1 --port $Porta --log-level warning
