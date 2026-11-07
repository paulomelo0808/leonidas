"""Resolve o nome falado de um arquivo ou pasta em caminhos reais da home."""

import os
from pathlib import Path

from leonidas.arquivos.raizes import dentro_da_home, pastas_conhecidas
from leonidas.texto import normalizar

PROFUNDIDADE = 3  # níveis abaixo da home
LIMITE_VISITAS = 5000
IGNORAR = {"node_modules", "__pycache__", "snap", "venv"}


def _chave(nome: str) -> str:
    return normalizar(nome.replace("_", " "))


def _compacta(chave: str) -> str:
    """Sem espaços: o Whisper junta e separa palavras ("leocopia" / "leo copia")."""
    return chave.replace(" ", "")
 

def _percorrer(home: Path):
    """Entradas visíveis da home, sem seguir symlinks, com limites."""
    visitas = 0
    fila = [(home, 0)]
    while fila:
        pasta, nivel = fila.pop(0)
        try:
            entradas = sorted(os.scandir(pasta), key=lambda e: e.name)
        except OSError:
            continue
        for entrada in entradas:
            if entrada.name.startswith(".") or entrada.is_symlink():
                continue
            visitas += 1
            if visitas > LIMITE_VISITAS:
                return
            yield entrada
            if (
                entrada.is_dir(follow_symlinks=False)
                and nivel + 1 < PROFUNDIDADE
                and entrada.name not in IGNORAR
            ):
                fila.append((Path(entrada.path), nivel + 1))
   

def _casa(chave: str, entrada: os.DirEntry, quer_pasta: bool) -> bool:
    if entrada.is_dir(follow_symlinks=False) != quer_pasta:
        return False
    procurado = _compacta(chave)
    if procurado == _compacta(_chave(entrada.name)):
        return True
    # Arquivo: a extensão é opcional ("relatório" acha relatorio.pdf).
    return not quer_pasta and procurado == _compacta(
        _chave(Path(entrada.name).stem)
    )

def _procurar(falado: str, home: Path, quer_pasta: bool) -> tuple[Path, ...]:
    chave = _chave(falado)
    if not chave:
        return ()
    achados = [
        Path(e.path)
        for e in _percorrer(home)
        if _casa(chave, e, quer_pasta)
    ]
    return tuple(c for c in achados if dentro_da_home(c, home))


def resolver_pasta(falado: str, home: Path) -> tuple[Path, ...]:
    """Pasta padrão pelo nome ("downloads") ou pasta da home pelo nome exato."""
    home = Path(home)
    chave = _chave(falado)
    if chave:
        procurado = _compacta(chave)
        for nome, pasta in pastas_conhecidas(home).items():
            if _compacta(nome) == procurado:
                return (pasta,)
    return _procurar(falado, home, quer_pasta=True)


def resolver_arquivo(falado: str, home: Path) -> tuple[Path, ...]:
    """Arquivos cujo nome (com ou sem extensão) é exatamente o falado."""
    return _procurar(falado, Path(home), quer_pasta=False)