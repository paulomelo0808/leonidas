import logging

import leonidas.skills  # noqa: F401
from leonidas import cerebro, registry
from leonidas.confirmacao import Confirmacao, Gerente
from leonidas.encerrar import Encerrar
from leonidas.router import interpretar

logger = logging.getLogger(__name__)

_gerente = Gerente()


def _executar(texto: str) -> str:
    intencao = interpretar(texto)
    if intencao is None:
        return cerebro.perguntar(texto) or "Não entendi."
    resultado = registry.executar(intencao.skill, intencao.argumentos)
    if isinstance(resultado, Confirmacao):
        _gerente.registrar(resultado)
        return resultado.pergunta
    return resultado


def _tratar(texto: str) -> str:
    resposta = _gerente.resolver(texto)
    if resposta is not None:
        return resposta
    return _executar(texto)


def processar(texto: str) -> str:
    try:
        return _tratar(texto)
    except Encerrar:
        raise
    except Exception:
        logger.exception("Erro ao processar: %r", texto)
        return "Algo deu errado."