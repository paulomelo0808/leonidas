"""O que o site pode pedir ao Leo por texto. Consultas e abrir programas; só o que está nesta lista.

Não passa pelo despacho de propósito: um texto digitado nunca responde a uma
pergunta feita por voz, não confirma nada e não ensina correções ao Leo.
"""
import logging

import leonidas.skills  # noqa: F401
from leonidas import perguntas, registry
from leonidas.router import interpretar

log = logging.getLogger(__name__)

PERMITIDAS = frozenset({
    "status", "app_aberto", "clima_agora", "clima_previsao", "clima_chuva",
    "abrir_app", "agenda",
})
RECUSA = ("Por aqui só abro programas e consulto agenda, memória, processador, "
          "disco, internet e clima. Um pedido por vez.")


def preparar(texto: str):
    """A função que responde ao texto, ou None se o site não pode pedir isso."""
    intencao = interpretar(texto)
    if intencao is None:
        # Digitar já é de propósito: pergunta vai direto ao modelo, que não age.
        return perguntas.responder if perguntas.parece_pergunta(texto) else None
    if intencao.skill not in PERMITIDAS:
        return None

    def responder(_texto: str) -> str:
        try:
            resultado = registry.executar(intencao.skill, intencao.argumentos)
        except Exception:
            log.exception("Interface: falha em %s", intencao.skill)
            return "Algo deu errado."
        return resultado if isinstance(resultado, str) else RECUSA

    return responder
