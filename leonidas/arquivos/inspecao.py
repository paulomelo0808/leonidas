"""Tamanho e contagem de um arquivo ou pasta, com limite para não travar o Leo."""

import os
import stat
from dataclasses import dataclass
from pathlib import Path

LIMITE_VISITAS = 100_000  # arquivos olhados antes de desistir de somar


@dataclass(frozen=True)
class Resumo:
    tamanho: int  # bytes; links simbólicos não contam
    arquivos: int  # no primeiro nível, sem os ocultos
    pastas: int  # no primeiro nível, sem as ocultas
    incompleto: bool = False  # True se o limite cortou a soma


def _primeiro_nivel(pasta: Path) -> tuple[int, int]:
    arquivos = pastas = 0
    try:
        with os.scandir(pasta) as entradas:
            for entrada in entradas:
                if entrada.name.startswith("."):
                    continue
                if entrada.is_dir(follow_symlinks=False):
                    pastas += 1
                else:
                    arquivos += 1
    except OSError:
        pass
    return arquivos, pastas


def _somar(pasta: Path, limite: int) -> tuple[int, bool]:
    total = visitas = 0
    for raiz, _pastas, nomes in os.walk(pasta):  # não segue links para pastas
        for nome in nomes:
            visitas += 1
            if visitas > limite:
                return total, True
            try:
                info = os.lstat(os.path.join(raiz, nome))
            except OSError:
                continue
            if stat.S_ISREG(info.st_mode):
                total += info.st_size
    return total, False


def inspecionar(caminho: Path, limite: int = LIMITE_VISITAS) -> Resumo:
    caminho = Path(caminho)
    if caminho.is_dir():
        total, incompleto = _somar(caminho, limite)
        arquivos, pastas = _primeiro_nivel(caminho)
        return Resumo(total, arquivos, pastas, incompleto)
    try:
        return Resumo(caminho.stat().st_size, 0, 0)
    except OSError:
        return Resumo(0, 0, 0)
