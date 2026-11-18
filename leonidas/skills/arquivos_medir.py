"""Skills de medir: espaço ocupado e quantidade de itens de um arquivo ou pasta."""

from pathlib import Path

from leonidas.arquivos import falas, inspecao
from leonidas.registry import skill
from leonidas.skills import arquivos as base


def _ocupa(item: Path) -> str:
    resumo = inspecao.inspecionar(item)
    medida = falas.tamanho_falado(resumo.tamanho)
    if resumo.incompleto:
        return f"{item.name} ocupa pelo menos {medida}; é grande demais para medir por inteiro."
    return f"{item.name} ocupa {medida}."


def _quantos(pasta: Path) -> str:
    resumo = inspecao.inspecionar(pasta)
    if not (resumo.arquivos or resumo.pastas):
        return f"A pasta {pasta.name} está vazia."
    return f"Em {pasta.name} há {falas.contagem_falada(resumo.arquivos, resumo.pastas)}."


@skill(
    "tamanho",
    parametros=("tipo", "nome"),
    descricao="Diz quanto espaço ocupa um arquivo ou pasta.",
    exemplo="quanto ocupa a pasta Projeto",
)
def tamanho(tipo: str, nome: str) -> str:
    item = base._um(tipo, nome, desempatar=True, navegando=True)
    if isinstance(item, str):
        return item
    return _ocupa(item)


@skill(
    "tamanho_atual",
    descricao="Diz quanto espaço ocupa a pasta atual da navegação.",
    exemplo="quanto ocupa esta pasta",
)
def tamanho_atual() -> str:
    pasta = base._navegacao.atual()
    if pasta is None:
        return "Abra uma pasta primeiro."
    return _ocupa(pasta)


@skill(
    "contar",
    parametros=("nome",),
    descricao="Diz quantos arquivos e pastas há dentro de uma pasta.",
    exemplo="quantos arquivos tem na pasta Downloads",
)
def contar(nome: str) -> str:
    pasta = base._um("pasta", nome, desempatar=True, navegando=True)
    if isinstance(pasta, str):
        return pasta
    return _quantos(pasta)


@skill(
    "contar_atual",
    descricao="Diz quantos arquivos e pastas há na pasta atual da navegação.",
    exemplo="quantos arquivos tem aqui",
)
def contar_atual() -> str:
    pasta = base._navegacao.atual()
    if pasta is None:
        return "Abra uma pasta primeiro."
    return _quantos(pasta)