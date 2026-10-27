"""Limpeza da transcrição do Whisper e do texto falado."""
import re
import unicodedata

# Frases que o Whisper inventa em silêncio ou ruído (comparadas sem acento nem pontuação).
ALUCINACOES = {
    "fim",
    "obrigado",
    "obrigada",
    "tchau",
    "ate a proxima",
    "legendas pela comunidade amara org",
    "hum",
    "hmm",
    "ahn",
    "uhm",
}

_EMOJI = re.compile("[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]")


def _chave(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", sem_acento.lower()).split())


def limpar_transcricao(texto: str) -> str:
    """Tira vírgulas, junta palavras repetidas em sequência e descarta alucinações."""
    texto = re.sub(r"[,;…]+", " ", texto)
    texto = re.sub(r"\b(\w+)(\s+\1\b)+", r"\1", texto, flags=re.IGNORECASE)
    texto = " ".join(texto.split())
    if _chave(texto) in ALUCINACOES:
        return ""
    return texto


def sem_emoji(texto: str) -> str:
    return _EMOJI.sub("", texto)
