"""Controle local do Spotify (desktop) por MPRIS, via gdbus.

Instantâneo e sem internet, ao contrário da Web API. Se o gdbus não existir ou o
Spotify não estiver aberto, tudo devolve None/False: quem chama nunca precisa tratar erro.
"""
import re
import subprocess

DESTINO = "org.mpris.MediaPlayer2.spotify"
CAMINHO = "/org/mpris/MediaPlayer2"
INTERFACE = "org.mpris.MediaPlayer2.Player"
PROPRIEDADES = "org.freedesktop.DBus.Properties.Get"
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


def estado() -> str | None:
    """'Playing', 'Paused' ou 'Stopped'; None se o Spotify não está aberto aqui."""
    saida = _gdbus(PROPRIEDADES, INTERFACE, "PlaybackStatus")
    achado = re.search(r"'(Playing|Paused|Stopped)'", saida or "")
    return achado.group(1) if achado else None


def esta_tocando() -> bool:
    return estado() == "Playing"


def posicao_s() -> float | None:
    """Segundos já tocados da faixa atual; None se não der para saber."""
    saida = _gdbus(PROPRIEDADES, INTERFACE, "Position")
    achado = re.search(r"int64 (-?\d+)", saida or "")
    return int(achado.group(1)) / 1_000_000 if achado else None


def pausar() -> bool:
    return _gdbus(f"{INTERFACE}.Pause") is not None


def retomar() -> bool:
    return _gdbus(f"{INTERFACE}.Play") is not None


def proxima() -> bool:
    return _gdbus(f"{INTERFACE}.Next") is not None


def anterior() -> bool:
    return _gdbus(f"{INTERFACE}.Previous") is not None