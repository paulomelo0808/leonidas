from dataclasses import dataclass
from typing import Callable

from leonidas.confirmacao import Confirmacao


@dataclass(frozen=True)
class Skill:
    nome: str
    funcao: Callable[..., str | Confirmacao]
    parametros: tuple[str, ...]
    destrutiva: bool = False
    previa: Callable[..., str | Confirmacao] | None = None
    descricao: str = ""
    exemplo: str = ""


_SKILLS: dict[str, Skill] = {}


def skill(nome, parametros=(), destrutiva=False, previa=None, descricao="", exemplo=""):
    def decorador(funcao):
        if nome in _SKILLS:
            raise ValueError(f"Skill duplicada: {nome}")
        _SKILLS[nome] = Skill(
            nome,
            funcao,
            tuple(parametros),
            destrutiva,
            previa,
            descricao,
            exemplo,
        )
        return funcao

    return decorador


def obter(nome: str) -> Skill | None:
    return _SKILLS.get(nome)


def todas() -> tuple[Skill, ...]:
    return tuple(sorted(_SKILLS.values(), key=lambda s: s.nome))


def executar(nome: str, argumentos: dict) -> str | Confirmacao:
    alvo = obter(nome)
    if alvo is None:
        raise KeyError(f"Skill inexistente: {nome}")
    if set(argumentos) != set(alvo.parametros):
        raise ValueError(f"Parâmetros inválidos para {nome}: {sorted(argumentos)}")
    return alvo.funcao(**argumentos)