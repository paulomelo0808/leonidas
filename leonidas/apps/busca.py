from difflib import SequenceMatcher

from leonidas.apps.indice import App
from leonidas.texto import normalizar

LIMIAR = 0.75
LIMIAR_ESTRITO = 0.9


def _similaridade(consulta: str, termo: str) -> float:
    if consulta == termo:
        return 1.0
    if consulta in termo.split():
        return 0.9
    return SequenceMatcher(None, consulta, termo).ratio()


def pontuar(consulta: str, app: App) -> float:
    return max((_similaridade(consulta, t) for t in app.termos), default=0.0)


def buscar(nome: str, indice: list[App], minimo: float = LIMIAR) -> App | None:
    consulta = normalizar(nome)
    if not consulta:
        return None
    melhor = max(indice, key=lambda app: pontuar(consulta, app), default=None)
    if melhor and pontuar(consulta, melhor) >= minimo:
        return melhor
    return None