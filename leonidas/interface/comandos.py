"""O que o site pode pedir ao Leo por texto. Consultas e abrir programas; só o que está nesta lista.

Não passa pelo despacho de propósito: um texto digitado nunca responde a uma
pergunta feita por voz, não confirma nada e não ensina correções ao Leo.
"""
import logging

import leonidas.skills  # noqa: F401
from leonidas import composto, perguntas, registry
from leonidas.router import interpretar

log = logging.getLogger(__name__)

PERMITIDAS = frozenset({
    "status", "app_aberto", "clima_agora", "clima_previsao", "clima_chuva",
    "abrir_app", "agenda",
    "git_status", "projeto_estado", "capacidades",
})
RECUSA = ("Por aqui só abro programas e consulto agenda, memória, processador, "
          "disco, internet e clima.")


def preparar(texto: str):
    """A função que responde ao texto, ou None se o site não pode pedir isso."""
    pedidos = composto.dividir(texto)
    if pedidos:
        intencoes = [intencao for _, intencao in pedidos]
    else:
        intencao = interpretar(texto)
        if intencao is None:
            # Digitar já é de propósito: pergunta vai direto ao modelo, que não age.
            pergunta = perguntas.parece_pergunta(texto) or perguntas.parece_continuacao(texto)
            return perguntas.responder if pergunta else None
        intencoes = [intencao]
    if any(i.skill not in PERMITIDAS for i in intencoes):
        return None

    def responder(_texto: str) -> str:
        respostas = []
        for intencao in intencoes:
            try:
                resultado = registry.executar(intencao.skill, intencao.argumentos)
            except Exception:
                log.exception("Interface: falha em %s", intencao.skill)
                resultado = "Algo deu errado."
            respostas.append(resultado if isinstance(resultado, str) else RECUSA)
        return " ".join(respostas)

    return responder
