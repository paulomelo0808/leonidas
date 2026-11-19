from leonidas.configuracao import ajuste, frases
from leonidas.registry import skill


@skill(
    "configurar",
    parametros=("pedido",),
    descricao="Ajusta configurações que podem mudar por voz, como a velocidade da fala.",
    exemplo="fala mais devagar",
)
def configurar(pedido: str) -> str:
    achado = frases.opcao_do_pedido(pedido)
    if achado is None:
        return "Não sei ajustar isso."
    opcao, sentido = achado
    return ajuste.ajustar(opcao.chave, sentido)


@skill(
    "consultar_config",
    parametros=("alvo",),
    descricao="Diz o valor atual de uma configuração, como a velocidade da fala.",
    exemplo="qual a velocidade da fala",
)
def consultar_config(alvo: str) -> str:
    opcao = frases.opcao_do_alvo(alvo)
    if opcao is None:
        return "Não sei dizer isso."
    return ajuste.consultar(opcao.chave)