"""Transcrição de fala com o faster-whisper (CPU)."""
import logging
import os

import numpy as np

from leonidas.texto import normalizar

logger = logging.getLogger(__name__)

MODELO = "medium"  # o "small" é ~2,5x mais rápido, mas erra mais (e perdia o "sim")
BEAM_SIZE = 1  # decodificação direta: mais rápida e igual nos comandos curtos
THREADS = os.cpu_count() or 4
IDIOMA = "pt"

MINIMO_PALAVRAS_ECO = 3
MINIMO_SEQUENCIA_ECO = 4  # palavras da dica, na ordem, para contar como eco
FRACAO_ECO = 0.8  # parte do texto que precisa vir da dica
MINIMO_PALAVRAS_SO_NOMES = 2  # texto só de nomes de apps da dica, sem verbo
MINIMO_PALAVRAS_VOCABULARIO = 5  # eco embaralhado ou com blocos repetidos
FRACAO_VOCABULARIO = 0.85  # parte do texto feita só de palavras da dica

DICA_PADRAO = "Abra, feche, maximize, minimize, restaure: Chrome, Spotify, Zed, Bruno, Calculadora."


def pcm_para_vetor(pcm: bytes) -> np.ndarray:
    """PCM int16 mono em bytes -> vetor float32 em [-1, 1]."""
    pcm = pcm[: len(pcm) // 2 * 2]
    return np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0


def _maior_subsequencia(a: list[str], b: list[str]) -> int:
    """Tamanho da maior sequência de palavras comum às duas listas, na mesma ordem."""
    anterior = [0] * (len(b) + 1)
    for x in a:
        atual = [0]
        for j, y in enumerate(b, 1):
            atual.append(anterior[j - 1] + 1 if x == y else max(anterior[j], atual[j - 1]))
        anterior = atual
    return anterior[-1]


def _so_vocabulario_da_dica(palavras: list[str], palavras_dica: list[str]) -> bool:
    """True se o texto é longo e quase todo feito de palavras da dica, em qualquer ordem."""
    if len(palavras) < MINIMO_PALAVRAS_VOCABULARIO:
        return False
    vocabulario = set(palavras_dica)
    dentro = sum(1 for p in palavras if p in vocabulario)
    return dentro >= FRACAO_VOCABULARIO * len(palavras)


def _so_nomes_de_apps(palavras: list[str], dica: str) -> bool:
    """True se o texto tem 2+ palavras, todas nomes de apps da dica (sem verbo de comando)."""
    if len(palavras) < MINIMO_PALAVRAS_SO_NOMES:
        return False
    nomes = set(normalizar(dica.partition(":")[2]).split())
    return bool(nomes) and all(p in nomes for p in palavras)
    

def repete_a_dica(texto: str, dica: str) -> bool:
    """True se a transcrição parece a dica devolvida (sinal de que não havia fala)."""
    palavras = normalizar(texto).split()
    # Palavras repetidas em sequência ("restaure, restaure") contam como uma só.
    palavras = [p for i, p in enumerate(palavras) if i == 0 or p != palavras[i - 1]]
    if _so_nomes_de_apps(palavras, dica):
        return True
    if len(palavras) < MINIMO_PALAVRAS_ECO:
        return False
    palavras_dica = normalizar(dica).split()
    if f" {' '.join(palavras)} " in f" {' '.join(palavras_dica)} ":
        return True
    comuns = _maior_subsequencia(palavras, palavras_dica)
    if comuns >= MINIMO_SEQUENCIA_ECO and comuns >= FRACAO_ECO * len(palavras):
        return True
    return _so_vocabulario_da_dica(palavras, palavras_dica)


def _carregar_whisper(nome: str):
    from faster_whisper import WhisperModel  # tardio: só quem ouve paga o custo

    return WhisperModel(nome, device="cpu", compute_type="int8", cpu_threads=THREADS)
    

class Transcritor:
    """Carrega o modelo na primeira transcrição e o reaproveita."""

    def __init__(self, modelo: str = MODELO, carregar=None):
        self._nome = modelo
        self._carregar = carregar or _carregar_whisper
        self._modelo = None

    def _decodificar(self, audio, dica: str) -> str:
        segmentos, _ = self._modelo.transcribe(
            audio, language=IDIOMA, initial_prompt=dica or None, beam_size=BEAM_SIZE
        )
        return " ".join(s.text.strip() for s in segmentos).strip()

    def transcrever(self, pcm: bytes, dica: str = "") -> str:
        audio = pcm_para_vetor(pcm)
        if audio.size == 0:
            return ""
        if self._modelo is None:
            self._modelo = self._carregar(self._nome)
        texto = self._decodificar(audio, dica)
        if dica and repete_a_dica(texto, dica):
            # Falas curtas ("sim") fazem o Whisper devolver a dica: tenta de novo sem ela.
            logger.debug("Transcrição repete a dica; tentando sem dica: %r", texto)
            texto = self._decodificar(audio, "")
            if repete_a_dica(texto, dica):
                return ""
        return texto
