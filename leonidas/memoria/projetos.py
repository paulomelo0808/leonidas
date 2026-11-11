"""Projetos do vault: as pastas de 10-Projetos e os apelidos da nota-hub."""
import re
from dataclasses import dataclass
from pathlib import Path

from leonidas.memoria.notas import vault

PASTA = "10-Projetos"
_FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


@dataclass(frozen=True)
class Projeto:
    nome: str
    apelidos: tuple[str, ...] = ()

    def nomes(self) -> tuple[str, ...]:
        return (self.nome, *self.apelidos)


def _itens(front: str) -> list[str]:
    """Valores de 'aliases', em linha ([a, b]) ou em lista (- a)."""
    em_linha = re.search(r"^aliases:[ \t]*\[(.*?)\][ \t]*$", front, re.MULTILINE)
    if em_linha:
        itens = em_linha.group(1).split(",")
    else:
        bloco = re.search(
            r"^aliases:[ \t]*\n((?:[ \t]*-[^\n]*(?:\n|$))+)", front, re.MULTILINE
        )
        itens = re.findall(r"-[ \t]*(.+)", bloco.group(1)) if bloco else []
    limpos = (i.strip().strip("'\"") for i in itens)
    return [i for i in limpos if i]


def _apelidos(hub: Path) -> tuple[str, ...]:
    try:
        bruto = hub.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ()
    achou = _FRONT.match(bruto)
    return tuple(_itens(achou.group(1))) if achou else ()


def listar(raiz: Path | None = None) -> list[Projeto]:
    pasta = vault(raiz) / PASTA
    if not pasta.is_dir():
        return []
    return [
        Projeto(p.name, _apelidos(p / f"{p.name}.md"))
        for p in sorted(pasta.iterdir())
        if p.is_dir() and not p.name.startswith(".")
    ]
