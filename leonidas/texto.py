import re
import unicodedata


def normalizar(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto.lower())
    sem_acento = "".join(
        c for c in decomposto if unicodedata.category(c) != "Mn"
    )
    sem_pontuacao = re.sub(r"[^\w\s]", " ", sem_acento)
    return " ".join(sem_pontuacao.split())


# Só o "e" sem acento: "é" é verbo e fica na frase.
_CONECTIVO = re.compile(r"^\s*(?:(?:e|então|entao|aí)\b[\s,.…]*)+", re.IGNORECASE)


def sem_conectivo(texto: str) -> str:
    """Tira o "e", "então" ou "aí" com que a fala costuma começar."""
    return _CONECTIVO.sub("", texto).strip() or texto
