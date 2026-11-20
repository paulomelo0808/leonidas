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


@skill(
    "definir_config",
    parametros=("alvo", "numero"),
    descricao="Define uma configuração por voz num valor exato, como a velocidade da fala.",
    exemplo="velocidade da fala em 1,1",
)
def definir_config(alvo: str, numero: str) -> str:
    opcao = frases.opcao_do_alvo(alvo)
    if opcao is None:
        return "Não sei ajustar isso."
    try:
        valor = float(".".join(numero.split()))
    except ValueError:
        return "Não entendi o valor."
    return ajuste.definir(opcao.chave, valor)


@skill(
    "restaurar_config",
    parametros=("alvo",),
    descricao="Volta uma configuração por voz ao valor padrão.",
    exemplo="volta a velocidade da fala ao padrão",
)
def restaurar_config(alvo: str) -> str:
    opcao = frases.opcao_do_alvo(alvo)
    if opcao is None:
        return "Não sei ajustar isso."
    return ajuste.restaurar(opcao.chave)