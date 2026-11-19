"""Medidas de nível de áudio (funções puras, sem microfone)."""
import numpy as np
from leonidas import configuracao


def rms(dados: bytes) -> float:
    """RMS de um bloco PCM int16, sem o componente contínuo."""
    dados = dados[: len(dados) // 2 * 2]
    amostras = np.frombuffer(dados, dtype=np.int16).astype(np.float32)
    if amostras.size == 0:
        return 0.0
    amostras -= amostras.mean()
    return float(np.sqrt(np.mean(amostras**2)))


def calcular_limiar(valores: list[float]) -> float:
     """Limiar de voz a partir do ruído ambiente medido em silêncio."""
     minimo = float(configuracao.atual().valor("voz.limiar_minimo"))
     if not valores:
         return minimo
     mediana = float(np.median(valores))
     p90 = float(np.percentile(valores, 90))
     return max(minimo, mediana * 2.0, p90 * 1.5)
     