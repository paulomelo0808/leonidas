"""Distingue uma resposta de recusa ou erro de uma resposta normal."""
from leonidas.texto import normalizar


def parece_falha(resposta: str) -> bool:
    """Recusas e erros começam com "não ..." ou "Algo deu errado"."""
    texto = normalizar(resposta)
    return texto.split()[:1] == ["nao"] or texto.startswith("algo deu errado")
