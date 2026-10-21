from dataclasses import dataclass
from typing import Sequence

from leonidas.apps.busca import LIMIAR, buscar
from leonidas.apps.indice import App
from leonidas.janelas.listagem import Janela


@dataclass(frozen=True)
class Alvo:
    """app=None: não conheço o programa. janelas vazias: conheço, mas não está aberto."""

    app: App | None
    janelas: tuple[Janela, ...]


def _casa(janela: Janela, app: App) -> bool:
    classe = janela.wm_class.lower()
    chaves = {c.lower() for c in (app.wm_class, app.id) if c}
    return any(
        classe == c or classe.startswith(c + ".") or classe.endswith("." + c)
        for c in chaves
    )


def janelas_do_app(app: App, janelas: Sequence[Janela]) -> tuple[Janela, ...]:
    return tuple(j for j in janelas if _casa(j, app))


def resolver(
    nome: str,
    indice: list[App],
    janelas: Sequence[Janela],
    minimo: float = LIMIAR,
) -> Alvo:
    abertos = [app for app in indice if janelas_do_app(app, janelas)]
    app = buscar(nome, abertos, minimo)
    if app:
        return Alvo(app, janelas_do_app(app, janelas))
    return Alvo(buscar(nome, indice, minimo), ())


def resolver_ativa(
    janelas: Sequence[Janela], id_ativo: str | None
) -> tuple[Janela, ...]:
    return tuple(j for j in janelas if j.id == id_ativo)