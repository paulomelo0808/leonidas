"""Dois ou três pedidos na mesma frase: "mostre a memória e como está o tempo".

Só divide quando cada pedaço é um comando por si só e os seguintes começam como
pedido. Assim "toca Chitãozinho e Xororó" continua inteiro.
"""
import re

import leonidas.skills  # noqa: F401
from leonidas import registry
from leonidas.router import interpretar
from leonidas.texto import normalizar

MAXIMO = 3
SEPARADOR = re.compile(r",?\s+e\s+(?:depois\s+|também\s+|tambem\s+)?", re.IGNORECASE)
COMECOS = frozenset("""mostre mostra abra abre abrir feche fecha toque toca pausa pause
verifique maximize minimize aumenta aumente diminui diminua volume como qual quais
quanto quantos vai me copie mova exclua apague renomeie crie esvazie""".split())
TEXTO_LIVRE = frozenset({"anotar", "eco"})  # o "e" faz parte do que foi ditado
RECUSA = "Não junto pedidos que precisam de confirmação. Peça um de cada vez."


def _comeca_como_pedido(parte: str) -> bool:
    frase = normalizar(parte)
    return frase.startswith("o que ") or frase.split(" ", 1)[0] in COMECOS


def dividir(texto: str) -> list | None:
    """[(pedaço, intenção), ...] se a frase traz mais de um pedido; senão None."""
    partes = SEPARADOR.split(texto.strip().rstrip(".!?… "))
    if not 2 <= len(partes) <= MAXIMO:
        return None
    if not all(_comeca_como_pedido(p) for p in partes[1:]):
        return None
    intencoes = [interpretar(p) for p in partes]
    if any(i is None or i.skill in TEXTO_LIVRE for i in intencoes):
        return None
    return list(zip(partes, intencoes))


def pede_confirmacao(pedidos: list) -> bool:
    """Ações destrutivas e o "sair" não entram em frase composta."""
    return any(
        i.skill == "sair" or registry.obter(i.skill).destrutiva for _, i in pedidos
    )
