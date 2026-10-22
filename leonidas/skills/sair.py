from leonidas.encerrar import Encerrar
from leonidas.registry import skill


@skill("sair")
def sair() -> str:
    raise Encerrar("Até logo.")