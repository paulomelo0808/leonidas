"""Skill de desfazer a última ação com arquivos e pastas."""

from leonidas.arquivos import historico
from leonidas.arquivos.acoes import ErroAcao
from leonidas.confirmacao import Confirmacao
from leonidas.registry import skill


def _desfazer(entrada: historico.Entrada) -> str:
    try:
        with historico.HISTORICO.pausado():
            entrada.desfazer()
    except ErroAcao as erro:
        return str(erro)
    finally:
        historico.HISTORICO.retirar(entrada)  # deu certo ou não, sai da lista
    return entrada.sucesso


def desfazer_acao() -> str | Confirmacao:
    entrada = historico.HISTORICO.ultima()
    if entrada is None:
        return "Não tenho nenhuma ação com arquivos para desfazer."
    return Confirmacao(f"{entrada.pergunta} Diga sim ou não.", lambda: _desfazer(entrada))


skill(
    "desfazer_acao",
    (),
    True,
    desfazer_acao,
    descricao=(
        "Desfaz a última ação com arquivos ou pastas (copiar, mover, criar, renomear, "
        "excluir, compactar, extrair), se foi há menos de 30 minutos."
    ),
    exemplo="desfaça a última ação",
)(desfazer_acao)