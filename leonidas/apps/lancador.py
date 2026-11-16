import shutil
import subprocess
from pathlib import Path

from leonidas.apps.indice import App


def _em_escopo(comando: list[str]) -> list[str]:
    """Roda num scope próprio do systemd, quando há systemd-run."""
    if shutil.which("systemd-run"):
        return ["systemd-run", "--user", "--scope", "--quiet", "--collect", "--", *comando]
    return comando


def _comando(app: App, arquivos: tuple[Path, ...] = ()) -> list[str]:
    return _em_escopo(["gio", "launch", str(app.caminho), *map(str, arquivos)])


def comando_terminal(pasta: Path) -> list[str]:
    return _em_escopo(["gnome-terminal", f"--working-directory={pasta}"])


def _executar(comando: list[str]) -> bool:
    try:
        subprocess.run(
            comando,
            check=True,
            timeout=10,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def lancar(app: App, arquivos: tuple[Path, ...] = ()) -> bool:
    return _executar(_comando(app, arquivos))


def lancar_terminal(pasta: Path) -> bool:
    return _executar(comando_terminal(pasta))
