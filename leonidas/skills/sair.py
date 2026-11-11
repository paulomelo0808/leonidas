from leonidas.encerrar import Encerrar
from leonidas.registry import skill


@skill(
    "sair",
    descricao="Encerra o assistente.",
    exemplo="sair",
)
def sair() -> str:
    raise Encerrar("Até logo.")