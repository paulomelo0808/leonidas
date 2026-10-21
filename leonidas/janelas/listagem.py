import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class Janela:
    id: str
    desktop: int
    wm_class: str  # formato "instancia.Classe", como o wmctrl mostra
    titulo: str

def id_ativo() -> str | None:
    try:
        resultado = subprocess.run(
            ["xdotool", "getactivewindow"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        return f"0x{int(resultado.stdout):08x}"
    except (OSError, subprocess.SubprocessError, ValueError):
        return None

def interpretar_linha(linha: str) -> Janela | None:
    partes = linha.split(None, 4)
    if len(partes) < 4:
        return None
    id_janela, desktop, wm_class, _host, *resto = partes
    try:
        numero = int(desktop)
    except ValueError:
        return None
    return Janela(id_janela, numero, wm_class, resto[0] if resto else "")


def interpretar_saida(saida: str) -> list[Janela]:
    janelas = (interpretar_linha(linha) for linha in saida.splitlines())
    return [janela for janela in janelas if janela]


def listar_janelas() -> list[Janela]:
    resultado = subprocess.run(
        ["wmctrl", "-lx"],
        capture_output=True,
        text=True,
        check=True,
        timeout=5,
    )
    return interpretar_saida(resultado.stdout)