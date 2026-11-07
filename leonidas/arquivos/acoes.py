"""Copiar, mover e mandar para a lixeira, só dentro da home e sem sobrescrever."""

import shutil
import subprocess
from pathlib import Path

from leonidas.arquivos.raizes import dentro_da_home, pastas_conhecidas

TEMPO_LIXEIRA = 30  # segundos


class ErroAcao(Exception):
    """Falha esperada: a mensagem já é a resposta para o usuário."""


def _verificar_origem(origem: Path, home: Path) -> None:
    if not dentro_da_home(origem, home):
        raise ErroAcao("Só mexo em arquivos da sua pasta pessoal.")
    if not origem.exists() and not origem.is_symlink():
        raise ErroAcao(f"{origem.name} não existe mais.")
    protegidos = {Path(home).resolve()}
    protegidos |= {p.resolve() for p in pastas_conhecidas(home).values()}
    if origem.resolve() in protegidos:
        raise ErroAcao(f"{origem.name} é uma pasta principal; não mexo nela.")


def _destino(origem: Path, pasta: Path, home: Path) -> Path:
    if not dentro_da_home(pasta, home):
        raise ErroAcao("Só mexo em arquivos da sua pasta pessoal.")
    if not pasta.is_dir():
        raise ErroAcao(f"A pasta {pasta.name} não existe.")
    destino = pasta / origem.name
    if destino.exists() or destino.is_symlink():
        raise ErroAcao(f"Já existe {origem.name} em {pasta.name}.")
    if origem.is_dir() and pasta.resolve().is_relative_to(origem.resolve()):
        raise ErroAcao("Não posso colocar uma pasta dentro dela mesma.")
    return destino


def copiar(origem: Path, pasta: Path, home: Path) -> Path:
    origem, pasta, home = Path(origem), Path(pasta), Path(home)
    _verificar_origem(origem, home)
    destino = _destino(origem, pasta, home)
    try:
        if origem.is_dir():
            shutil.copytree(origem, destino, symlinks=True)
        else:
            shutil.copy2(origem, destino)
    except OSError as erro:
        raise ErroAcao(f"Não consegui copiar {origem.name}.") from erro
    return destino


def mover(origem: Path, pasta: Path, home: Path) -> Path:
    origem, pasta, home = Path(origem), Path(pasta), Path(home)
    _verificar_origem(origem, home)
    destino = _destino(origem, pasta, home)
    try:
        shutil.move(str(origem), str(destino))
    except OSError as erro:
        raise ErroAcao(f"Não consegui mover {origem.name}.") from erro
    return destino


def lixeira(origem: Path, home: Path, rodar=subprocess.run) -> None:
    """Manda para a lixeira do GNOME (recuperável); nunca apaga de vez."""
    origem, home = Path(origem), Path(home)
    _verificar_origem(origem, home)
    try:
        resultado = rodar(
            ["gio", "trash", "--", str(origem)],
            capture_output=True,
            timeout=TEMPO_LIXEIRA,
        )
    except (OSError, subprocess.TimeoutExpired) as erro:
        raise ErroAcao(f"Não consegui mandar {origem.name} para a lixeira.") from erro
    if resultado.returncode != 0:
        raise ErroAcao(f"Não consegui mandar {origem.name} para a lixeira.")