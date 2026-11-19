"""Síntese de fala com o Piper, tocada pelo aplay."""
import io
import logging
import subprocess
import wave
from pathlib import Path

from leonidas import configuracao


logger = logging.getLogger(__name__)

MODELO = Path.home() / ".local/share/leonidas/piper/pt_BR-cadu-medium.onnx"
TIMEOUT_TOCAR_S = 60


def _config_sintese(velocidade: float):
    from piper import SynthesisConfig  # tardio, como o PiperVoice

    return SynthesisConfig(length_scale=velocidade)


def sintetizar(voz, texto: str, velocidade: float | None = None) -> bytes:
     """Gera um WAV (bytes) com o texto falado pela voz do Piper."""
     if velocidade is None:
        velocidade = configuracao.atual().valor("fala.velocidade")
     buffer = io.BytesIO()
     with wave.open(buffer, "wb") as arquivo:
        voz.synthesize_wav(
            texto, arquivo, syn_config=_config_sintese(velocidade)
        )
        return buffer.getvalue()


def tocar(wav: bytes) -> bool:
    """Toca um WAV pelo aplay (via stdin). Devolve False se falhar."""
    try:
        resultado = subprocess.run(
            ["aplay", "-q"],
            input=wav,
            capture_output=True,
            timeout=TIMEOUT_TOCAR_S,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        logger.exception("Falha ao tocar o áudio")
        return False
    if resultado.returncode != 0:
        erro = resultado.stderr.decode(errors="replace")[:200]
        logger.warning("aplay falhou (código %s): %s", resultado.returncode, erro)
        return False
    return True


def _carregar_piper(modelo: Path):
    from piper import PiperVoice  # tardio: só quem fala paga o custo

    return PiperVoice.load(modelo)


class Falador:
    """Carrega a voz na primeira fala e a reaproveita nas seguintes."""

    def __init__(self, modelo: Path = MODELO, carregar=None):
        self._modelo = modelo
        self._carregar = carregar or _carregar_piper
        self._voz = None

    def falar(self, texto: str) -> bool:
        texto = texto.strip()
        if not texto:
            return False
        try:
            if self._voz is None:
                self._voz = self._carregar(self._modelo)
            return tocar(sintetizar(self._voz, texto))
        except Exception:
            logger.exception("Falha ao falar")
            return False
