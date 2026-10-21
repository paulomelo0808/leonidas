from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Skill:
    nome: str
    funcao: Callable[..., str]
    parametros: tuple[str, ...]
    destrutiva: bool = False


_SKILLS: dict[str, Skill] = {}


def skill(nome, parametros=(), destrutiva=False):
    def decorador(funcao):
        if nome in _SKILLS:
            raise ValueError(f"Skill duplicada: {nome}")
        _SKILLS[nome] = Skill(nome, funcao, tuple(parametros), destrutiva)
        return funcao

    return decorador


def obter(nome: str) -> Skill | None:
    return _SKILLS.get(nome)


def executar(nome: str, argumentos: dict) -> str:
    alvo = obter(nome)
    if alvo is None:
        raise KeyError(f"Skill inexistente: {nome}")
    if set(argumentos) != set(alvo.parametros):
        raise ValueError(f"Parâmetros inválidos para {nome}: {sorted(argumentos)}")
    return alvo.funcao(**argumentos)