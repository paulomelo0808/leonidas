"""Gera o Capacidades.md na raiz do repositório.

Uso: .venv/bin/python -m leonidas.memoria.gerar_capacidades
"""
import asyncio
from pathlib import Path

from leonidas.memoria import capacidades

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "Capacidades.md"


def ferramentas_mcp() -> list[tuple[str, str]]:
    from leonidas.mcp_hermes import mcp

    return [(t.name, t.description or "") for t in asyncio.run(mcp.list_tools())]


def gerar(destino: Path = DESTINO) -> Path:
    destino.write_text(capacidades.completo(ferramentas_mcp()), encoding="utf-8")
    return destino


if __name__ == "__main__":
    print(gerar())
