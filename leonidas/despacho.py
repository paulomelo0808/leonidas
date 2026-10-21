import leonidas.skills  # noqa: F401
from leonidas import registry
from leonidas.router import interpretar


def processar(texto: str) -> str:
    intencao = interpretar(texto)
    if intencao is None:
        return "Não entendi."
    return registry.executar(intencao.skill, intencao.argumentos)