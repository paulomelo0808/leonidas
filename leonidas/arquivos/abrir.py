"""Abre um arquivo ou pasta da home com o programa padrão."""

import shutil
import subprocess
from pathlib import Path

from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.raizes import dentro_da_home

TEMPO = 10  # segundos
BLOQUEADAS = {".desktop"}  # atalhos de programa: o caminho certo é "abra o <app>"


def comando(caminho: Path, com_scope: bool) -> list[str]:
    abrir = ["gio", "open", str(caminho)]
    if com_scope:
        # Scope próprio: o programa não fecha junto com o reinício do serviço.
        return [
            "systemd-run", "--user", "--scope", "--quiet", "--collect", "--",
            *abrir,
        ]
    return abrir


def abrir(caminho: Path, home: Path, rodar=subprocess.run) -> None:
    caminho, home = Path(caminho), Path(home)
    if not dentro_da_home(caminho, home):
        raise ErroAcao("Só mexo em arquivos da sua pasta pessoal.")
    if not caminho.exists():
        raise ErroAcao(f"{caminho.name} não existe mais.")
    if caminho.suffix.lower() in BLOQUEADAS:
        raise ErroAcao("Não abro atalhos de programa por aqui; peça o programa pelo nome.")
    try:
        rodar(
            comando(caminho, shutil.which("systemd-run") is not None),
            check=True,
            timeout=TEMPO,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except (OSError, subprocess.SubprocessError) as erro:
        raise ErroAcao(f"Não consegui abrir {caminho.name}.") from erro