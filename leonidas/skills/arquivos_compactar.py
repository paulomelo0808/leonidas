"""Skills de compactar em zip e extrair zip ou tar."""

from leonidas.arquivos import compactacao
from leonidas.arquivos.acoes import ErroAcao
from leonidas.registry import skill
from leonidas.skills import arquivos as base

_MB = compactacao.LIMITE // (1024 * 1024)


@skill(
    "compactar",
    parametros=("tipo", "nome"),
    descricao=f"Compacta um arquivo ou pasta em zip, ao lado do original, até {_MB} MB.",
    exemplo="compacte a pasta Projeto",
)
def compactar(tipo: str, nome: str) -> str:
    origem = base._um(tipo, nome, desempatar=True, navegando=True)
    if isinstance(origem, str):
        return origem
    try:
        destino = compactacao.compactar(origem, base._home())
    except ErroAcao as erro:
        return str(erro)
    return f"Compactei {origem.name} em {destino.name}."


@skill(
    "extrair",
    parametros=("nome",),
    descricao=f"Extrai um zip ou tar para uma pasta nova ao lado dele, até {_MB} MB.",
    exemplo="extraia o arquivo pacote",
)
def extrair(nome: str) -> str:
    origem = base._um("arquivo", nome, desempatar=True, navegando=True)
    if isinstance(origem, str):
        return origem
    try:
        destino = compactacao.extrair(origem, base._home())
    except ErroAcao as erro:
        return str(erro)
    return f"Extraí {origem.name} para a pasta {destino.name}."