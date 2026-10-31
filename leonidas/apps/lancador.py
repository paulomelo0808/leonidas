import shutil
import subprocess

from leonidas.apps.indice import App


def _comando(app: App) -> list[str]:
    abrir = ["gio", "launch", str(app.caminho)]
    if shutil.which("systemd-run"):
        return ["systemd-run", "--user", "--scope", "--quiet", "--collect", "--", *abrir]
    return abrir


def lancar(app: App) -> bool:
    try:
        subprocess.run(
            _comando(app),
            check=True,
            timeout=10,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True