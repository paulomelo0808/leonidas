import re
from dataclasses import dataclass

from leonidas.regras import REGRAS
from leonidas.texto import normalizar


@dataclass(frozen=True)
class Intencao:
    skill: str
    argumentos: dict[str, str]


_COMPILADAS = [(re.compile(padrao), skill) for padrao, skill in REGRAS]


def interpretar(texto: str) -> Intencao | None:
    limpo = normalizar(texto)
    for padrao, skill in _COMPILADAS:
        achou = padrao.match(limpo)
        if achou:
            argumentos = achou.groupdict()
            if "original" in argumentos:
                argumentos["original"] = texto.strip()
            return Intencao(skill, argumentos)
    return None