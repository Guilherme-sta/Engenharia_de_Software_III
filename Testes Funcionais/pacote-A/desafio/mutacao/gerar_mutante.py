"""Gera app_mutante.py: cópia do sistema do Pacote A com dois defeitos propositais.

Uso (na pasta pacote-A/desafio/mutacao):
    python gerar_mutante.py
    python app_mutante.py        # sobe na porta 5000, como o original

O sistema original (../../sistema/app.py) NÃO é alterado. Os defeitos são:
    D1. Limite de disciplinas aceita 6 (comparação com MAX_DISCIPLINAS afrouxada em 1).
    D2. A matrícula não desconta vaga (linha "vagas -= 1" neutralizada).

Cada trecho é trocado por substituição de texto exata. Se algum trecho não aparecer
exatamente uma vez, o script para com erro e não grava nada.
"""
import pathlib
import sys

PASTA = pathlib.Path(__file__).resolve().parent
ORIGINAL = PASTA.parent.parent / "sistema" / "app.py"
MUTANTE = PASTA / "app_mutante.py"

DEFEITOS = [
    (
        "D1 - limite de disciplinas aceita 6",
        "    if len(codigos) > MAX_DISCIPLINAS:\n",
        "    if len(codigos) > MAX_DISCIPLINAS + 1:  # MUTANTE D1: aceita 6\n",
    ),
    (
        "D2 - vaga não é descontada",
        '            DISCIPLINAS[c]["vagas"] -= 1\n',
        '            pass  # MUTANTE D2: vaga não é descontada\n',
    ),
]


def main():
    if not ORIGINAL.is_file():
        sys.exit(f"ERRO: sistema original não encontrado em {ORIGINAL}")

    # Leitura em modo texto: CRLF vira "\n", então os trechos abaixo valem nos dois casos
    texto = ORIGINAL.read_text(encoding="utf-8")

    for nome, trecho, troca in DEFEITOS:
        ocorrencias = texto.count(trecho)
        if ocorrencias != 1:
            sys.exit(
                f"ERRO ({nome}): o trecho {trecho.strip()!r} apareceu {ocorrencias} "
                f"vez(es) em {ORIGINAL}; era esperado exatamente 1. "
                "O sistema mudou? Nada foi gravado."
            )
        texto = texto.replace(trecho, troca)

    MUTANTE.write_text(texto, encoding="utf-8")
    print(f"Mutante gravado em {MUTANTE}")
    for nome, _, _ in DEFEITOS:
        print(f"  - {nome}")


if __name__ == "__main__":
    main()
