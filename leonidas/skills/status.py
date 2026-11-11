from leonidas.apps.indice import obter_indice
from leonidas.janelas import mensagens
from leonidas.janelas.alvo import resolver
from leonidas.janelas.listagem import listar_janelas
from leonidas.registry import skill
from leonidas.status.itens import ITENS, SINONIMOS, canonico


@skill(
    "status",
    parametros=("item",),
    descricao="Informa memória, CPU, disco, internet, IP e processos do computador.",
    exemplo="mostre a memória do computador",
)
def status(item: str) -> str:
    nome = SINONIMOS.get(canonico(item))
    if nome is None:
        return "Não sei medir isso ainda."
    medir, falar = ITENS[nome]
    try:
        return falar(medir())
    except OSError:
        return "Não consegui medir isso agora."


@skill(
    "app_aberto",
    parametros=("nome",),
    descricao="Diz se um programa está aberto.",
    exemplo="o Chrome está aberto",
)
def app_aberto(nome: str) -> str:
    resolvido = resolver(nome, obter_indice(), listar_janelas())
    if resolvido.app is None:
        return mensagens.desconhecido(nome)
    if resolvido.janelas:
        return f"{resolvido.app.nome} está aberto."
    return f"{resolvido.app.nome} não está aberto."