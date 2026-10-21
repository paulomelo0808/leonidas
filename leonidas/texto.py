import re
import unicodedata


def normalizar(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto.lower())
    sem_acento = "".join(
        c for c in decomposto if unicodedata.category(c) != "Mn"
    )
    sem_pontuacao = re.sub(r"[^\w\s]", " ", sem_acento)
    return " ".join(sem_pontuacao.split())