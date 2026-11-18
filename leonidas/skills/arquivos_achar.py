"""Skill de achar onde um arquivo ou pasta está."""

from pathlib import Path

from leonidas.arquivos.acoes import ErroAcao
from leonidas.registry import skill
from leonidas.skills import arquivos as base


def _lugar(pasta: Path, home: Path) -> str:
    try:
        partes = pasta.relative_to(home).parts
    except ValueError:
        return f"em {pasta.name}"
    if not partes:
        return "na sua pasta pessoal"
    if len(partes) == 1:
        return f"em {partes[0]}"
    return f"em {partes[-1]}, dentro de {partes[-2]}"


@skill(
    "onde_esta",
    parametros=("tipo", "nome"),
    descricao="Diz em que pasta um arquivo ou pasta está e abre essa pasta.",
    exemplo="onde está o arquivo relatório",
)
def onde_esta(tipo: str, nome: str) -> str:
    achados = base._resolver_navegando(tipo, nome)
    if not achados:
        artigo = "a pasta" if tipo == "pasta" else "o arquivo"
        return f"Não encontrei {artigo} {nome}."
    if len(achados) > 1:
        onde = ", ".join(sorted({c.parent.name for c in achados})[:3])
        return f"Achei {len(achados)} {tipo}s chamados {nome}, em {onde}."
    item = achados[0]
    resposta = f"{item.name} está {_lugar(item.parent, base._home())}."
    try:
        base._janela.ir_para(item.parent)
    except ErroAcao:
        return f"{resposta} Não consegui abrir a pasta."
    base._navegacao.lembrar(item.parent)  # a próxima busca parte daí
    return resposta
