"""Como o Leo fala tamanhos e contagens (vírgula decimal, como no status do PC)."""

_UNIDADES = ("byte", "kilobyte", "megabyte", "gigabyte", "terabyte")


def tamanho_falado(total: int) -> str:
    """Bytes em palavras, na base 1000 como o app Arquivos: "12,3 megabytes"."""
    valor, indice = float(total), 0
    while round(valor, 1) >= 1000 and indice < len(_UNIDADES) - 1:
        valor /= 1000
        indice += 1
    if indice == 0:
        quantidade = int(total)
        return f"{quantidade} {_UNIDADES[0]}{'' if quantidade == 1 else 's'}"
    numero = f"{valor:.1f}".replace(".", ",").removesuffix(",0")
    return f"{numero} {_UNIDADES[indice]}{'' if numero == '1' else 's'}"


def contagem_falada(arquivos: int, pastas: int) -> str:
    """"2 arquivos e 1 pasta"; "nada" se não houver nenhum dos dois."""
    partes = []
    if arquivos:
        partes.append(f"{arquivos} arquivo{'' if arquivos == 1 else 's'}")
    if pastas:
        partes.append(f"{pastas} {'pasta' if pastas == 1 else 'pastas'}")
    return " e ".join(partes) or "nada"
