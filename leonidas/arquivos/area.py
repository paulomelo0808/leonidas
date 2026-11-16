"""Copia texto para a área de transferência (xclip, xsel ou wl-copy, o que houver)."""

import os
import shutil
import subprocess

from leonidas.arquivos.acoes import ErroAcao

_FERRAMENTAS = (
    ("wl-copy", ["wl-copy"]),
    ("xclip", ["xclip", "-selection", "clipboard"]),
    ("xsel", ["xsel", "--clipboard", "--input"]),
)
TEMPO = 5  # segundos


def _escolher(achar, ambiente):
    ordem = list(_FERRAMENTAS)
    if not ambiente.get("WAYLAND_DISPLAY"):
        ordem.sort(key=lambda f: f[0] == "wl-copy")  # fora do Wayland, wl-copy por último
    for nome, comando in ordem:
        if achar(nome):
            return comando
    return None


def copiar_texto(
    texto: str, rodar=subprocess.run, achar=shutil.which, ambiente=os.environ
) -> None:
    comando = _escolher(achar, ambiente)
    if comando is None:
        raise ErroAcao("Não tenho como copiar para a área de transferência. Falta instalar o xclip.")
    try:
        # Sem pipes de saída: o xclip e o wl-copy ficam em segundo plano servindo
        # o texto, e esperar pela saída deles travaria.
        resultado = rodar(
            comando,
            input=texto.encode(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=TEMPO,
        )
    except (OSError, subprocess.TimeoutExpired) as erro:
        raise ErroAcao("Não consegui copiar para a área de transferência.") from erro
    if resultado.returncode != 0:
        raise ErroAcao("Não consegui copiar para a área de transferência.")
