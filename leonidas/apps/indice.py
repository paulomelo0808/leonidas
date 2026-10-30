import shlex
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from leonidas.apps.leitura import ler_entrada
from leonidas.texto import normalizar

# A primeira pasta tem prioridade quando o mesmo app aparece em duas.
PASTAS = (
    Path.home() / ".local/share/applications",
    Path.home() / ".local/share/flatpak/exports/share/applications",
    Path("/var/lib/flatpak/exports/share/applications"),
    Path("/usr/share/applications"),
)

# Executáveis que só empacotam o app: o nome deles não é a classe da janela.
EMPACOTADORES = {"env", "flatpak", "snap", "sh", "bash", "gtk-launch", "xdg-open"}


@dataclass(frozen=True)
class App:
    id: str
    nome: str
    caminho: Path
    termos: tuple[str, ...]
    wm_class: str = ""
    nome_falado: str = ""


def _visivel(dados: dict[str, str]) -> bool:
    return (
        dados.get("Type") == "Application"
        and "Name" in dados
        and dados.get("NoDisplay", "false").lower() != "true"
        and dados.get("Hidden", "false").lower() != "true"
    )


def _termos(dados: dict[str, str], caminho: Path) -> tuple[str, ...]:
    brutos = (
        dados["Name"],
        dados.get("Name[pt_BR]", ""),
        dados.get("GenericName", ""),
        caminho.stem.split(".")[-1],
    )
    limpos = (normalizar(t) for t in brutos)
    return tuple(dict.fromkeys(t for t in limpos if t))


def _classe_do_exec(comando: str) -> str:
    """Nome do executável de Exec=, usado como classe da janela quando o .desktop
    não declara StartupWMClass (ex.: gnome-calculator)."""
    try:
        partes = shlex.split(comando)
    except ValueError:
        return ""
    if not partes:
        return ""
    nome = Path(partes[0]).name
    return "" if nome in EMPACOTADORES else nome


def criar_app(caminho: Path) -> App | None:
    dados = ler_entrada(caminho)
    if not _visivel(dados):
        return None
    wm_class = dados.get("StartupWMClass") or _classe_do_exec(dados.get("Exec", ""))
    nome_falado = dados.get("Name[pt_BR]") or dados["Name"]
    return App(caminho.stem, dados["Name"], caminho, _termos(dados, caminho), wm_class, nome_falado)


def montar_indice(pastas=PASTAS) -> list[App]:
    apps: dict[str, App] = {}
    for pasta in pastas:
        for caminho in sorted(pasta.glob("*.desktop")):
            app = criar_app(caminho)
            if app:
                apps.setdefault(app.id, app)
    return list(apps.values())


@cache
def obter_indice() -> list[App]:
    return montar_indice()
