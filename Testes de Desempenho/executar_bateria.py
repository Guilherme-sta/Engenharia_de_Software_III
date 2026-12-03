"""
Executa as baterias de teste do Trabalho 1, UMA EXECUÇÃO POR VEZ, com o sistema-alvo em
outro processo (em segundo plano), zerando o estado antes de cada execução e registrando
início, fim, duração e código de saída em resultados/execucoes.jsonl.

É só uma automação dos mesmos comandos que o README mostra para rodar à mão
(Terminal 1 = sistema; Terminal 2 = Locust).

Uso (na pasta "Testes de Desempenho", com o .venv ativado):
    python executar_bateria.py exemplo-A
    python executar_bateria.py desafio-A  [--rep 1,2,3] [--tipos carga,pico,estresse]
    python executar_bateria.py exemplo-B
    python executar_bateria.py desafio-B  [--rep 1,2,3]
    python executar_bateria.py projeto    [--rep 1,2,3]

Como cada parte zera o sistema
    Pacote A ......... POST http://127.0.0.1:5000/api/admin/reset (127.0.0.1, não localhost:
                       ver resultados/diagnostico_localhost.txt)
    Pacote B ......... POST http://127.0.0.1:8000/api/reset (as consultas de cursos são só
                       leitura; o reset zera as inscrições, conforme o README do kit)
    Projeto anterior . servidor reiniciado por subir_servidor.ps1 com CÓPIA NOVA dos JSON.
                       Exceção: a recuperação roda logo depois do estresse 2 no MESMO
                       servidor (é justamente o estado deixado pelo estresse que se avalia).
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PY = sys.executable
RESULTADOS = RAIZ / "resultados"
REGISTRO = RESULTADOS / "execucoes.jsonl"
LOGS_SERVIDOR = Path(os.getenv("TEMP", RAIZ)) / "desempenho-logs-servidor"
PAUSA_ENTRE_EXECUCOES_S = 10

SERVIDORES = {
    "A": {"cmd": [PY, "app.py"], "cwd": RAIZ / "pacote-A" / "sistema",
          "saude": "http://127.0.0.1:5000/health", "reset": "http://127.0.0.1:5000/api/admin/reset",
          "host": "http://127.0.0.1:5000"},
    "B": {"cmd": [PY, "app.py"], "cwd": RAIZ / "pacote-B",
          "saude": "http://127.0.0.1:8000/", "reset": "http://127.0.0.1:8000/api/reset",
          "host": "http://127.0.0.1:8000"},
    "P": {"cmd": ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                  str(RAIZ / "projeto-anterior" / "subir_servidor.ps1"), "-Python", PY],
          "cwd": RAIZ / "projeto-anterior",
          "saude": "http://127.0.0.1:8001/laboratorios/", "reset": None,
          "host": "http://127.0.0.1:8001"},
}
CRITERIO = str(Path("comum") / "criterio_parada.py")


def http(url, metodo="GET", tentativas=1, espera=1.0):
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, method=metodo, data=b"{}" if metodo == "POST" else None,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status
        except Exception:  # noqa: BLE001 - servidor ainda subindo
            if i + 1 == tentativas:
                raise
            time.sleep(espera)


class Servidor:
    def __init__(self, chave):
        self.cfg = SERVIDORES[chave]
        self.chave = chave
        self.proc = None

    def subir(self):
        LOGS_SERVIDOR.mkdir(parents=True, exist_ok=True)
        log = open(LOGS_SERVIDOR / f"servidor_{self.chave}_{datetime.now():%H%M%S}.log", "w")
        self.proc = subprocess.Popen(self.cfg["cmd"], cwd=self.cfg["cwd"], stdout=log, stderr=subprocess.STDOUT,
                                     creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        http(self.cfg["saude"], tentativas=60, espera=0.5)
        print(f"  servidor {self.chave} no ar (pid {self.proc.pid})", flush=True)

    def descer(self):
        if self.proc and self.proc.poll() is None:
            subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True)
            self.proc.wait(timeout=30)
        self.proc = None
        time.sleep(2)

    def zerar(self):
        if self.cfg["reset"]:
            return http(self.cfg["reset"], "POST", tentativas=10) == 200
        return None


def rodar(parte, nome, pasta, args_locust, servidor, env_extra=None, tipo="", rep="",
          pausa_depois=PAUSA_ENTRE_EXECUCOES_S):
    """Uma execução do Locust. pausa_depois = 0 quando a próxima é a recuperação, que deve
    começar logo depois do estresse."""
    saida = RESULTADOS / pasta
    saida.mkdir(parents=True, exist_ok=True)
    prefixo = Path("resultados") / pasta / nome      # relativo a RAIZ (cwd do Locust)
    cmd = ["python", "-m", "locust", *args_locust, "--host", servidor.cfg["host"], "--headless",
           "--only-summary", "--csv", str(prefixo), "--csv-full-history", "--html", f"{prefixo}.html"]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", **(env_extra or {})}
    http(servidor.cfg["saude"], tentativas=30)
    reset_ok = servidor.zerar()
    inicio = datetime.now()
    print(f"[{inicio:%H:%M:%S}] {parte} :: {nome} ...", flush=True)
    with open(RAIZ / f"{prefixo}.log", "w", encoding="utf-8") as log:
        log.write("$ " + " ".join(cmd) + "\n")   # "python" = o do .venv
        log.flush()
        proc = subprocess.run([PY, *cmd[1:]], cwd=RAIZ, env=env, stdout=log, stderr=subprocess.STDOUT)
    fim = datetime.now()
    # tracebacks do Locust trazem caminhos absolutos (com o nome do usuário): deixa relativos
    arq_log = RAIZ / f"{prefixo}.log"
    arq_log.write_text(arq_log.read_text(encoding="utf-8").replace(str(RAIZ) + os.sep, ""), encoding="utf-8")
    registro = {"parte": parte, "nome": nome, "tipo": tipo, "repeticao": rep,
                "inicio": inicio.isoformat(timespec="seconds"), "fim": fim.isoformat(timespec="seconds"),
                "duracao_s": round((fim - inicio).total_seconds(), 1), "codigo_saida": proc.returncode,
                "reset_antes": reset_ok, "arquivos": f"resultados/{pasta}/{nome}",
                "comando": " ".join(cmd[1:]), "env": env_extra or {}}
    with open(REGISTRO, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    print(f"           fim {fim:%H:%M:%S} ({registro['duracao_s']} s, saída {proc.returncode})", flush=True)
    time.sleep(pausa_depois)
    return registro


def exemplo_a(_):
    s = Servidor("A")
    s.subir()
    try:
        for tipo in ("carga", "estresse"):
            rodar("Exemplo A", f"exemplo_{tipo}", "pacote-A",
                  ["-f", f"{Path('pacote-A/exemplo/locustfile.py')},{CRITERIO}", "--stop-timeout", "10s"],
                  s, {"TIPO_TESTE": tipo}, tipo, "1")
    finally:
        s.descer()


def desafio_a(a):
    s = Servidor("A")
    s.subir()
    try:
        for r in a.rep:
            for tipo in a.tipos:
                rodar("Desafio A", f"desafio_{tipo}_r{r}", "pacote-A",
                      ["-f", str(Path("pacote-A/desafio/locustfile_matricula.py")), "--stop-timeout", "15s"],
                      s, {"TIPO_TESTE": tipo}, tipo, str(r))
    finally:
        s.descer()


def exemplo_b(_):
    s = Servidor("B")
    s.subir()
    try:
        rodar("Exemplo B", "exemplo_carga20_r1", "pacote-B",
              ["-f", f"{Path('pacote-B/exemplo/locustfile.py')},{CRITERIO}",
               "-u", "20", "-r", "2", "-t", "90s", "--stop-timeout", "5s"], s, None, "carga20", "1")
    finally:
        s.descer()


FASES_B = [("verif1", 1, 1, "15s"), ("ref5", 5, 1, "90s"), ("carga20", 20, 2, "90s"),
           ("estresse50", 50, 5, "90s"), ("estresse100", 100, 10, "90s"), ("recuperacao20", 20, 2, "90s")]


def desafio_b(a):
    s = Servidor("B")
    s.subir()
    try:
        for r in a.rep:
            for fase, u, taxa, t in FASES_B:
                rodar("Desafio B", f"desafio_{fase}_r{r}", "pacote-B",
                      ["-f", str(Path("pacote-B/desafio/desafio_locust.py")),
                       "-u", str(u), "-r", str(taxa), "-t", t, "--stop-timeout", "5s"], s, None, fase, str(r),
                      pausa_depois=0 if fase == "estresse100" else PAUSA_ENTRE_EXECUCOES_S)
    finally:
        s.descer()


FASES_P = [("carga30", 30, 3), ("estresse60", 60, 6), ("estresse120", 120, 12), ("recuperacao30", 30, 3)]


def projeto(a):
    s = Servidor("P")
    try:
        for r in a.rep:
            for fase, u, taxa in FASES_P:
                if not fase.startswith("recuperacao"):
                    s.descer()
                    s.subir()          # cópia nova e vazia dos JSON
                rodar("Projeto anterior", f"reservas_{fase}_r{r}", "projeto-anterior",
                      ["-f", str(Path("projeto-anterior/locustfile_reservas.py")),
                       "-u", str(u), "-r", str(taxa), "-t", "90s", "--stop-timeout", "10s"], s, None, fase, str(r),
                      pausa_depois=0 if fase == "estresse120" else PAUSA_ENTRE_EXECUCOES_S)
    finally:
        s.descer()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("parte", choices=["exemplo-A", "desafio-A", "exemplo-B", "desafio-B", "projeto"])
    p.add_argument("--rep", default="1,2,3", type=lambda v: [int(x) for x in v.split(",")])
    p.add_argument("--tipos", default="carga,pico,estresse", type=lambda v: v.split(","))
    a = p.parse_args()
    {"exemplo-A": exemplo_a, "desafio-A": desafio_a, "exemplo-B": exemplo_b,
     "desafio-B": desafio_b, "projeto": projeto}[a.parte](a)


if __name__ == "__main__":
    main()
