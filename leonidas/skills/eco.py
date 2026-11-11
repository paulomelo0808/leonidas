from leonidas.registry import skill


@skill(
    "eco",
    parametros=("texto",),
    descricao="Repete em voz alta o que você pedir.",
    exemplo="repita bom dia",
)
def eco(texto: str) -> str:
    return texto