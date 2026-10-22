import subprocess
from typing import Sequence

from leonidas.janelas.listagem import Janela

MAXIMIZADO = "maximized_vert,maximized_horz"

MODELOS = {
    "maximizar": [
        ["wmctrl", "-i", "-r", "{hex}", "-b", f"add,{MAXIMIZADO}"],
        ["wmctrl", "-i", "-a", "{hex}"],
    ],
    "minimizar": [
        ["xdotool", "windowminimize", "{dec}"],
    ],
    "restaurar": [
        ["wmctrl", "-i", "-r", "{hex}", "-b", f"remove,{MAXIMIZADO}"],
        ["wmctrl", "-i", "-a", "{hex}"],
    ],
    "fechar": [
        ["wmctrl", "-i", "-c", "{hex}"],
    ],
}


def comandos(acao: str, janela: Janela) -> list[list[str]]:
    valores = {"hex": janela.id, "dec": str(int(janela.id, 16))}
    return [[parte.format(**valores) for parte in comando] for comando in MODELOS[acao]]


def _rodar(comando: list[str]) -> bool:
    try:
        subprocess.run(
            comando,
            check=True,
            timeout=5,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def executar(acao: str, janelas: Sequence[Janela]) -> bool:
    todos = (c for janela in janelas for c in comandos(acao, janela))
    resultados = [_rodar(comando) for comando in todos]
    return all(resultados)