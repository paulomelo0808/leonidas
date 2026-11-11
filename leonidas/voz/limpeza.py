"""Limpeza da transcrição do Whisper e do texto falado."""
import re
import unicodedata
from leonidas.voz.correcao import corrigir_transcricao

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

# Trechos que o Whisper inventa em áudio sem fala (legendas e despedidas de vídeo).
TRECHOS_ALUCINADOS = (
    "amara org",
    "legendas pela comunidade",
    "obrigado por assistir",
    "inscreva se no canal",
    "conexoes com br",
)

_EMOJI = re.compile("[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]")


def _chave(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", sem_acento.lower()).split())


def limpar_transcricao(texto: str) -> str:
    """Tira vírgulas, junta palavras repetidas em sequência e descarta alucinações."""
    texto = re.sub(r"[,;…]+", " ", texto)
    texto = corrigir_transcricao(texto)
    texto = re.sub(r"\b(\w+)(\s+\1\b)+", r"\1", texto, flags=re.IGNORECASE)
    texto = " ".join(texto.split())
    chave = _chave(texto)
    if not chave or chave in ALUCINACOES or any(
        trecho in chave for trecho in TRECHOS_ALUCINADOS
    ):
        return ""
    return texto


def sem_emoji(texto: str) -> str:
    return _EMOJI.sub("", texto)
