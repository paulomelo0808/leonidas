"""Skill de abrir um arquivo ou pasta num programa escolhido."""

import re
from pathlib import Path

from leonidas.apps.indice import App
from leonidas.apps.lancador import lancar
from leonidas.apps.leitura import ler_entrada
from leonidas.arquivos.raizes import dentro_da_home
from leonidas.registry import skill
from leonidas.skills import apps as programas
from leonidas.skills import arquivos as base

_LIGACAO = re.compile(r"\s+(?:no|na|nos|nas|com|em)\s+")
_ARTIGO = re.compile(r"^(?:o|a|os|as)\s+")
_CODIGOS = ("%f", "%F", "%u", "%U")


def _aceita_arquivos(app: App) -> bool:
    """Só programas com %f/%F/%u/%U no Exec recebem arquivo; os outros o ignorariam."""
    try:
        comando = ler_entrada(app.caminho).get("Exec", "")
    except OSError:
        return False
    return any(codigo in comando for codigo in _CODIGOS)


def _cortes(resto: str):
    """Cada jeito de separar "<item> no <programa>", do último corte para o primeiro."""
    for achou in reversed(list(_LIGACAO.finditer(resto))):
        yield resto[: achou.start()], _ARTIGO.sub("", resto[achou.end():])


def _lancar(app: App, item: Path) -> str:
    if not dentro_da_home(item, base._home()):
        return "Só abro arquivos da sua pasta pessoal."
    if not _aceita_arquivos(app):
        return f"{app.nome} não abre arquivos nem pastas."
    if not lancar(app, (item,)):
        return f"Não consegui abrir {item.name} em {app.nome}."
    return f"Abrindo {item.name} com {app.nome}."


def _abrir_com(tipo: str, resto: str) -> str:
    if base._resolver_navegando(tipo, resto):
        return base._abrir(tipo, resto)  # o nome inteiro existe: vale como sempre
    erro_programa = None
    for nome, programa in _cortes(resto):
        if not base._resolver_navegando(tipo, nome):
            continue
        item = base._um(tipo, nome, desempatar=True, navegando=True)
        if isinstance(item, str):
            return item  # mais de um com esse nome
        app = programas._encontrar(programa)
        if app is None:
            erro_programa = f"Não encontrei um programa chamado {programa}."
            continue
        return _lancar(app, item)
    return erro_programa or base._um(tipo, resto, navegando=True)


@skill(
    "abrir_com",
    parametros=("tipo", "resto"),
    descricao="Abre um arquivo ou pasta num programa específico.",
    exemplo="abra a pasta Leonidas no Zed",
)
def abrir_com(tipo: str, resto: str) -> str:
    return _abrir_com(tipo, resto)
