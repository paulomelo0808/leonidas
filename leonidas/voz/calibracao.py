"""Calibração do limiar de voz medindo o ruído ambiente."""
from collections.abc import Iterator
from itertools import islice

from leonidas.voz.nivel import calcular_limiar, rms

ESTABILIZACAO_S = 1.5  # os primeiros instantes do arecord geram picos
MEDICAO_S = 1.0


def calibrar(
    blocos: Iterator[bytes],
    chunk_s: float,
    estabilizacao_s: float = ESTABILIZACAO_S,
    medicao_s: float = MEDICAO_S,
) -> float:
    """Descarta o início, mede o ruído e devolve o limiar de voz."""
    for _ in islice(blocos, round(estabilizacao_s / chunk_s)):
        pass
    valores = [rms(bloco) for bloco in islice(blocos, round(medicao_s / chunk_s))]
    return calcular_limiar(valores)
