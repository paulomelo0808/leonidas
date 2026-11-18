"""Skills dos atalhos de pastas: criar, esquecer e listar."""

from leonidas.arquivos.acoes import ErroAcao
from leonidas.registry import skill
from leonidas.skills import arquivos as base

MAXIMO_LISTA = 6  # atalhos falados de uma vez


@skill(
    "criar_atalho",
    parametros=("apelido",),
    descricao="Dá um apelido à pasta atual, para abri-la ou usá-la como destino só pelo apelido.",
    exemplo="chame esta pasta de projetos",
)
def criar_atalho(apelido: str) -> str:
    pasta = base._navegacao.atual()
    if pasta is None:
        return "Abra uma pasta primeiro."
    try:
        anterior = base._atalhos.definir(apelido, pasta, base._home())
    except ErroAcao as erro:
        return str(erro)
    if anterior is None:
        return f"Pronto, {apelido} agora abre {pasta.name}."
    return (
        f"Atualizei o atalho {apelido}; antes abria {anterior.name}, "
        f"agora abre {pasta.name}."
    )


@skill(
    "esquecer_atalho",
    parametros=("apelido",),
    descricao="Apaga um atalho de pasta; a pasta em si não é mexida.",
    exemplo="esqueça o atalho projetos",
)
def esquecer_atalho(apelido: str) -> str:
    try:
        nome = base._atalhos.remover(apelido)
    except ErroAcao as erro:
        return str(erro)
    if nome is None:
        return f"Não tenho um atalho chamado {apelido}."
    return f"Esqueci o atalho {nome}."


@skill(
    "listar_atalhos",
    descricao="Diz quais atalhos de pastas existem e para onde cada um leva.",
    exemplo="quais são os meus atalhos",
)
def listar_atalhos() -> str:
    itens = base._atalhos.listar(base._home())
    if not itens:
        return "Você ainda não tem atalhos. Abra uma pasta e diga: chame esta pasta de, e o nome."
    falados = [f"{nome}, que abre {pasta.name}" for nome, pasta in itens[:MAXIMO_LISTA]]
    texto = "; ".join(falados)
    if len(itens) > MAXIMO_LISTA:
        texto += f"; e mais {len(itens) - MAXIMO_LISTA}"
    quantos = "um atalho" if len(itens) == 1 else f"{len(itens)} atalhos"
    return f"Você tem {quantos}: {texto}."