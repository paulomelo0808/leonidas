import leonidas.skills  # noqa: F401
from leonidas import registry
from leonidas.confirmacao import Confirmacao, Gerente
from leonidas.router import interpretar

_gerente = Gerente()


def _executar(texto: str) -> str:
    intencao = interpretar(texto)
    if intencao is None:
        return "Não entendi."
    resultado = registry.executar(intencao.skill, intencao.argumentos)
    if isinstance(resultado, Confirmacao):
        _gerente.registrar(resultado)
        return resultado.pergunta
    return resultado


def processar(texto: str) -> str:
    resposta = _gerente.resolver(texto)
    if resposta is not None:
        return resposta
    return _executar(texto)