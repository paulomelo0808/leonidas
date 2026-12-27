"""Gera o Capacidades.md na raiz do repositório.

Uso: .venv/bin/python -m leonidas.memoria.gerar_capacidades
"""
from pathlib import Path

from leonidas.memoria import capacidades

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "Capacidades.md"


def gerar(destino: Path = DESTINO) -> Path:
    destino.write_text(capacidades.completo(), encoding="utf-8")
    return destino


if __name__ == "__main__":
    print(gerar())
