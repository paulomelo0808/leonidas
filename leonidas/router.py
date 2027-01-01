import re
from dataclasses import dataclass

from leonidas.regras import REGRAS
from leonidas.texto import normalizar, sem_conectivo


@dataclass(frozen=True)
class Intencao:
    skill: str
    argumentos: dict[str, str]


_COMPILADAS = [(re.compile(padrao), skill) for padrao, skill in REGRAS]


def interpretar(texto: str) -> Intencao | None:
    intencao = _casar(texto)
    if intencao is not None:
        return intencao
    resto = sem_conectivo(texto)
    return _casar(resto) if resto != texto else None


def _casar(texto: str) -> Intencao | None:
    limpo = normalizar(texto)
    for padrao, skill in _COMPILADAS:
        achou = padrao.match(limpo)
        if achou:
            argumentos = achou.groupdict()
            if "original" in argumentos:
                argumentos["original"] = texto.strip()
            return Intencao(skill, argumentos)
    return None