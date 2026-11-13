import shutil
import subprocess
from pathlib import Path

from leonidas.apps.indice import App


def _comando(app: App, arquivos: tuple[Path, ...] = ()) -> list[str]:
    abrir = ["gio", "launch", str(app.caminho), *map(str, arquivos)]
    if shutil.which("systemd-run"):
        return ["systemd-run", "--user", "--scope", "--quiet", "--collect", "--", *abrir]
    return abrir


def lancar(app: App, arquivos: tuple[Path, ...] = ()) -> bool:
    try:
        subprocess.run(
            _comando(app, arquivos),
            check=True,
            timeout=10,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True