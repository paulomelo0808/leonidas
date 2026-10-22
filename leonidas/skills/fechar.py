from typing import Sequence
from leonidas.apps.busca import LIMIAR_ESTRITO
from leonidas.apps.indice import App, obter_indice
from leonidas.confirmacao import Confirmacao
from leonidas.janelas import mensagens
from leonidas.janelas.acoes import executar
from leonidas.janelas.alvo import janelas_do_app, resolver
from leonidas.janelas.listagem import Janela, listar_janelas
from leonidas.registry import skill


def _fechar(app: App, janelas: Sequence[Janela]) -> str:
    if not executar("fechar", janelas):
        return f"Não consegui fechar {app.nome}."
    return f"Fechando {app.nome}."

def _fechar_as_atuais(app: App) -> str:
    # Relista: algumas janelas podem ter fechado entre a pergunta e o "sim".
    janelas = janelas_do_app(app, listar_janelas())
    if not janelas:
        return f"{app.nome} já foi fechado."
    return _fechar(app, janelas)

def _perguntar(app: App, quantidade: int) -> Confirmacao:
    pergunta = f"Fechar {quantidade} janelas de {app.nome}? Diga sim ou não."
    return Confirmacao(pergunta, lambda: _fechar_as_atuais(app))


@skill("fechar", parametros=("alvo",), destrutiva=True)
def fechar(alvo: str) -> str | Confirmacao:
    resolvido = resolver(alvo, obter_indice(), listar_janelas(), LIMIAR_ESTRITO)
    if resolvido.app is None:
        return mensagens.desconhecido(alvo)
    if not resolvido.janelas:
        return mensagens.sem_janelas(resolvido.app.nome)
    if len(resolvido.janelas) > 1:
        return _perguntar(resolvido.app, len(resolvido.janelas))
    return _fechar(resolvido.app, resolvido.janelas)
