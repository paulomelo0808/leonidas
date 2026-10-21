import subprocess

from leonidas.apps.indice import App


def lancar(app: App) -> bool:
    try:
        subprocess.run(
            ["gio", "launch", str(app.caminho)],
            check=True,
            timeout=10,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True