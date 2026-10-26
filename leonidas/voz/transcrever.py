"""Transcrição de fala com o faster-whisper (CPU)."""
import logging

import numpy as np

from leonidas.texto import normalizar

logger = logging.getLogger(__name__)

MODELO = "small"
IDIOMA = "pt"
MINIMO_PALAVRAS_ECO = 2
# Provisória: depois a lista de aplicativos virá do índice de apps.
DICA_PADRAO = "Abra, feche, maximize, minimize, restaure: Chrome, Spotify, Zed, Bruno, Calculadora."


def pcm_para_vetor(pcm: bytes) -> np.ndarray:
    """PCM int16 mono em bytes -> vetor float32 em [-1, 1]."""
    pcm = pcm[: len(pcm) // 2 * 2]
    return np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0


def repete_a_dica(texto: str, dica: str) -> bool:
    """True se a transcrição é um trecho contínuo da dica (sinal de que não havia fala)."""
    palavras = normalizar(texto).split()
    if len(palavras) < MINIMO_PALAVRAS_ECO:
        return False
    return f" {' '.join(palavras)} " in f" {normalizar(dica)} "


def _carregar_whisper(nome: str):
    from faster_whisper import WhisperModel  # tardio: só quem ouve paga o custo

    return WhisperModel(nome, device="cpu", compute_type="int8")


class Transcritor:
    """Carrega o modelo na primeira transcrição e o reaproveita."""

    def __init__(self, modelo: str = MODELO, carregar=None):
        self._nome = modelo
        self._carregar = carregar or _carregar_whisper
        self._modelo = None

    def transcrever(self, pcm: bytes, dica: str = "") -> str:
        audio = pcm_para_vetor(pcm)
        if audio.size == 0:
            return ""
        if self._modelo is None:
            self._modelo = self._carregar(self._nome)
        segmentos, _ = self._modelo.transcribe(
            audio, language=IDIOMA, initial_prompt=dica or None
        )
        texto = " ".join(s.text.strip() for s in segmentos).strip()
        if dica and repete_a_dica(texto, dica):
            logger.warning("Transcrição repete a dica; descartada: %r", texto)
            return ""
        return texto
