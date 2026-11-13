"""Skills da lixeira: abrir, esvaziar e recuperar o último item excluído."""

from leonidas.arquivos import lixeira
from leonidas.arquivos.acoes import ErroAcao
from leonidas.confirmacao import Confirmacao
from leonidas.registry import skill
from leonidas.skills import arquivos as base


@skill(
    "abrir_lixeira",
    descricao="Abre a lixeira no gerenciador de arquivos.",
    exemplo="abra a lixeira",
)
def abrir_lixeira() -> str:
    return base._executar(lixeira.abrir, "Abrindo a lixeira.")


def esvaziar_lixeira() -> str | Confirmacao:
    try:
        total = lixeira.contar()
    except ErroAcao as erro:
        return str(erro)
    if total == 0:
        return "A lixeira já está vazia."
    itens = "1 item" if total == 1 else f"{total} itens"
    return Confirmacao(
        f"Esvaziar a lixeira? Apago de vez {itens}. Diga sim ou não.",
        lambda: base._executar(lixeira.esvaziar, "Lixeira esvaziada."),
    )


def recuperar_ultimo() -> str | Confirmacao:
    home = base._home()
    try:
        item = lixeira.ultimo(home)
    except ErroAcao as erro:
        return str(erro)
    if item is None:
        return "Não há nada seu na lixeira para recuperar."
    nome, pasta = item.original.name, item.original.parent.name
    return Confirmacao(
        f"Recuperar {nome} para {pasta}? Diga sim ou não.",
        lambda: base._executar(
            lambda: lixeira.recuperar(item, home), f"Recuperei {nome}."
        ),
    )


skill(
    "esvaziar_lixeira",
    (),
    True,
    esvaziar_lixeira,
    descricao="Esvazia a lixeira de vez, dizendo quantos itens serão apagados.",
    exemplo="esvazie a lixeira",
)(esvaziar_lixeira)
skill(
    "recuperar_ultimo",
    (),
    True,
    recuperar_ultimo,
    descricao="Recupera da lixeira o último arquivo ou pasta excluído da pasta pessoal.",
    exemplo="recupere o último arquivo excluído",
)(recuperar_ultimo)
