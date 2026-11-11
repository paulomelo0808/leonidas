
from typing import Sequence

from leonidas.apps.indice import obter_indice
from leonidas.janelas import mensagens
from leonidas.janelas.acoes import executar
from leonidas.janelas.alvo import resolver, resolver_ativa
from leonidas.janelas.listagem import Janela, id_ativo, listar_janelas
from leonidas.janelas.verbos import ALVOS_ATIVA, GERUNDIO, VERBOS
from leonidas.registry import skill


def _agir(acao: str, janelas: Sequence[Janela], nome: str) -> str:
    if not executar(acao, janelas):
        return f"Não consegui {acao} {nome}."
    return f"{GERUNDIO[acao]} {nome}."

def _na_janela_ativa(acao: str) -> str:
    janelas = resolver_ativa(listar_janelas(), id_ativo())
    if not janelas:
        return "Não consegui identificar a janela ativa."
    return _agir(acao, janelas, "a janela ativa")

@skill(
    "janela",
    parametros=("acao", "alvo"),
    descricao="Maximiza, minimiza ou restaura a janela de um programa.",
    exemplo="maximize o Chrome",
)
def janela(acao: str, alvo: str | None) -> str:
    acao = VERBOS[acao]
    if not alvo or alvo in ALVOS_ATIVA:
        return _na_janela_ativa(acao)
    resolvido = resolver(alvo, obter_indice(), listar_janelas())
    if resolvido.app is None:
        return mensagens.desconhecido(alvo)
    if not resolvido.janelas:
        return mensagens.sem_janelas(resolvido.app.nome)
    return _agir(acao, resolvido.janelas, resolvido.app.nome)
