"""Controle local do Spotify (desktop) por MPRIS, via gdbus.

Instantâneo e sem internet, ao contrário da Web API. Se o gdbus não existir ou o
Spotify não estiver aberto, tudo devolve False: quem chama nunca precisa tratar erro.
"""
import subprocess

DESTINO = "org.mpris.MediaPlayer2.spotify"
CAMINHO = "/org/mpris/MediaPlayer2"
INTERFACE = "org.mpris.MediaPlayer2.Player"
TEMPO_LIMITE_S = 1.0


def _gdbus(metodo: str, *argumentos: str) -> str | None:
    """Chama um método MPRIS; devolve a saída, ou None se falhar."""
    comando = [
        "gdbus", "call", "--session",
        "--dest", DESTINO,
        "--object-path", CAMINHO,
        "--method", metodo,
        *argumentos,
    ]
    try:
        resultado = subprocess.run(
            comando, capture_output=True, text=True,
            timeout=TEMPO_LIMITE_S, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return resultado.stdout if resultado.returncode == 0 else None


def esta_tocando() -> bool:
    saida = _gdbus(
        "org.freedesktop.DBus.Properties.Get", INTERFACE, "PlaybackStatus"
    )
    return saida is not None and "Playing" in saida


def pausar() -> bool:
    return _gdbus(f"{INTERFACE}.Pause") is not None


def retomar() -> bool:
    return _gdbus(f"{INTERFACE}.Play") is not None
