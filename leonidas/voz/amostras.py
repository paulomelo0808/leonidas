"""Guarda por alguns dias o áudio de cada comando, com o que o Whisper entendeu.

Fica só neste computador, para separar "o áudio chegou cortado" de "o Whisper errou".
"""
import logging
import os
import time
import wave
from datetime import datetime
from pathlib import Path

from leonidas import configuracao
from leonidas.texto import normalizar

log = logging.getLogger(__name__)

TAXA = 16000
NOME_MAXIMO = 60


def pasta_padrao() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(base) / "leonidas" / "audios"


def _apagar_antigos(pasta: Path, dias: float) -> None:
    limite = time.time() - dias * 86400
    for arquivo in pasta.glob("*.wav"):
        if arquivo.stat().st_mtime < limite:
            arquivo.unlink()


def guardar(pcm: bytes, texto: str, pasta: Path | None = None, dias: float | None = None) -> None:
    """Grava o WAV com o texto no nome. Nunca derruba a voz se algo falhar."""
    try:
        if dias is None:
            dias = configuracao.atual().valor("voz.guardar_audios_dias")
        pasta = pasta or pasta_padrao()
        if pasta.is_dir():
            _apagar_antigos(pasta, dias)
        if dias <= 0:
            return
        pasta.mkdir(mode=0o700, parents=True, exist_ok=True)
        ouvido = normalizar(texto).replace(" ", "-")[:NOME_MAXIMO] or "vazio"
        arquivo = pasta / f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{ouvido}.wav"
        with wave.open(str(arquivo), "wb") as saida:
            saida.setnchannels(1)
            saida.setsampwidth(2)
            saida.setframerate(TAXA)
            saida.writeframes(pcm)
        arquivo.chmod(0o600)
    except Exception:  # noqa: BLE001 - diagnóstico não pode parar o assistente
        log.warning("Não consegui guardar o áudio", exc_info=True)
