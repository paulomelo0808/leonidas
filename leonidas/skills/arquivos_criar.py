"""Skills de criar pasta ou arquivo vazio e de renomear."""

from pathlib import Path

from leonidas.arquivos import acoes, frase
from leonidas.confirmacao import Confirmacao
from leonidas.registry import skill
from leonidas.skills import arquivos as base
from leonidas.texto import normalizar


def _rotulo(tipo: str) -> str:
    return "a pasta" if tipo == "pasta" else "o arquivo"


def _onde_criar(destino: str | None) -> Path | str:
    """A pasta dita, ou a pasta atual da navegação; texto de resposta se não der."""
    if destino is None:
        atual = base._navegacao.atual()
        if atual is None:
            return "Em qual pasta? Diga, por exemplo, dentro de Documentos."
        return atual
    return base._um("pasta", normalizar(destino), desempatar=True, navegando=True)


@skill(
    "criar",
    parametros=("tipo", "original"),
    descricao="Cria uma pasta ou um arquivo vazio, na pasta atual ou na pasta dita.",
    exemplo="crie a pasta Testes dentro de Documentos",
)
def criar(tipo: str, original: str) -> str:
    pedido = frase.interpretar_criar(original, tipo)
    if pedido is None:
        nome = "da pasta" if tipo == "pasta" else "do arquivo"
        return f"Não entendi o nome {nome}."
    nome, destino = pedido
    pasta = _onde_criar(destino)
    if isinstance(pasta, str):
        return pasta
    fazer = acoes.criar_pasta if tipo == "pasta" else acoes.criar_arquivo
    return base._executar(
        lambda: fazer(nome, pasta, base._home()),
        f"Criei {_rotulo(tipo)} {nome} em {pasta.name}.",
    )


def renomear_item(tipo: str, nome: str, original: str) -> str | Confirmacao:
    origem = base._origem(tipo, nome)
    if isinstance(origem, str):
        return origem
    novo = frase.interpretar_renomear(original, tipo)
    if novo is None:
        return "Não entendi o novo nome."
    if tipo == "arquivo" and not Path(novo).suffix and origem.suffix:
        novo += origem.suffix  # sem extensão dita, fica a do arquivo
    home = base._home()
    return Confirmacao(
        f"Renomear {base._de(origem)} para {novo}? Diga sim ou não.",
        lambda: base._executar(
            lambda: acoes.renomear(origem, novo, home),
            f"Renomeei {origem.name} para {novo}.",
        ),
    )


skill(
    "renomear",
    ("tipo", "nome", "original"),
    True,
    renomear_item,
    descricao="Renomeia um arquivo ou pasta.",
    exemplo="renomeie o arquivo relatório para Final",
)(renomear_item)
