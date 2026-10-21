from leonidas.registry import skill


@skill("eco", parametros=("texto",))
def eco(texto: str) -> str:
    return texto