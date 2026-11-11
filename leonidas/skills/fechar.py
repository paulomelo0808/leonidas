
from typing import Sequence

from leonidas.apps.busca import LIMIAR_ESTRITO
from leonidas.apps.indice import App, obter_indice
from leonidas.confirmacao import Confirmacao
from leonidas.janelas import mensagens
from leonidas.janelas.acoes import executar
from leonidas.janelas.alvo import janelas_do_app, resolver, resolver_ativa
from leonidas.janelas.listagem import Janela, id_ativo, listar_janelas
from leonidas.janelas.titulo import nome_curto
from leonidas.registry import skill


def _fechar(app: App, janelas: Sequence[Janela]) -> str:
    if not executar("fechar", janelas):
        return f"Não consegui fechar {app.nome}."
    return f"Fechando {app.nome}."


def _fechar_as_atuais(app: App, ids: set[str]) -> str:
    # Relista: algumas janelas podem ter fechado entre a pergunta e o "sim".
    janelas = tuple(
        j for j in janelas_do_app(app, listar_janelas()) if j.id in ids
    )
    if not janelas:
        return f"{app.nome} já foi fechado."
    return _fechar(app, janelas)


def _escolher(janelas: Sequence[Janela]) -> tuple[Janela, ...]:
    """A janela em destaque, se for do app; senão, todas as do app."""
    return resolver_ativa(janelas, id_ativo()) or tuple(janelas)


def _pergunta(app: App, janelas: Sequence[Janela]) -> str:
    if len(janelas) > 1:
        return f"Fechar {len(janelas)} janelas de {app.nome}? Diga sim ou não."
    nome = nome_curto(janelas[0], app.nome)
    if nome:
        return f"Fechar {app.nome} com {nome}? Diga sim ou não."
    return f"Fechar {app.nome}? Diga sim ou não."


def _confirmar(app: App, janelas: Sequence[Janela]) -> Confirmacao:
    alvo = _escolher(janelas)
    ids = {j.id for j in alvo}
    return Confirmacao(
        _pergunta(app, alvo),
        lambda: _fechar_as_atuais(app, ids),
    )


def _decidir(alvo: str, sempre_perguntar: bool) -> str | Confirmacao:
    resolvido = resolver(
        alvo, obter_indice(), listar_janelas(), LIMIAR_ESTRITO
    )

    if resolvido.app is None:
        return mensagens.desconhecido(alvo)

    if not resolvido.janelas:
        return mensagens.sem_janelas(resolvido.app.nome)

    if sempre_perguntar or len(resolvido.janelas) > 1:
        return _confirmar(resolvido.app, resolvido.janelas)

    return _fechar(resolvido.app, resolvido.janelas)


def _previa(alvo: str) -> str | Confirmacao:
    """Por voz: a pergunta já vem daqui, então o despacho não faz a genérica."""
    return _decidir(alvo, sempre_perguntar=True)


@skill(
    "fechar",
    parametros=("alvo",),
    destrutiva=True,
    previa=_previa,
    descricao="Fecha um programa, citando a aba ou o projeto aberto na pergunta de confirmação.",
    exemplo="feche o Chrome",
)
def fechar(alvo: str) -> str | Confirmacao:
    return _decidir(alvo, sempre_perguntar=False)
