"""Grava uma frase, do início da fala até o silêncio."""
from collections.abc import Iterator

from leonidas.voz.detector import DetectorFala, ParametrosFala
from leonidas.voz.nivel import rms


def gravar_frase(blocos: Iterator[bytes], parametros: ParametrosFala) -> bytes | None:
    """PCM da frase (com pré-roll), ou None se ninguém falou no tempo de espera."""
    detector = DetectorFala(parametros)
    for dados in blocos:
        if detector.alimentar(dados, rms(dados)):
            break
    return detector.audio()
