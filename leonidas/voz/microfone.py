"""Captura de áudio do microfone via arecord (PCM int16, mono)."""
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager

TAXA_AUDIO = 16000
CHUNK_S = 0.03
_BYTES_POR_AMOSTRA = 2


def bytes_por_bloco(taxa: int = TAXA_AUDIO, chunk_s: float = CHUNK_S) -> int:
    return round(taxa * chunk_s) * _BYTES_POR_AMOSTRA


def _comando(taxa: int) -> list[str]:
    return [
        "arecord", "-q", "-D", "default", "-f", "S16_LE",
        "-r", str(taxa), "-c", "1", "-t", "raw",
    ]


def _encerrar(processo) -> None:
    if processo.poll() is None:
        processo.terminate()
    try:
        processo.wait(timeout=1)
    except subprocess.TimeoutExpired:
        processo.kill()
        processo.wait()
    if processo.stdout is not None:
        processo.stdout.close()


@contextmanager
def capturar(
    taxa: int = TAXA_AUDIO,
    chunk_s: float = CHUNK_S,
    abrir=subprocess.Popen,
) -> Iterator[Iterator[bytes]]:
    """Abre o microfone e entrega um iterador de blocos PCM. Fecha ao sair."""
    try:
        processo = abrir(
            _comando(taxa), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )
    except OSError as erro:
        raise RuntimeError("Não foi possível iniciar o arecord.") from erro
    if processo.stdout is None:
        _encerrar(processo)
        raise RuntimeError("Não foi possível acessar o áudio do microfone.")
    tamanho = bytes_por_bloco(taxa, chunk_s)

    def blocos() -> Iterator[bytes]:
        while True:
            dados = processo.stdout.read(tamanho)
            if not dados:
                raise RuntimeError("O arecord encerrou o fluxo de áudio.")
            yield dados

    try:
        yield blocos()
    finally:
        _encerrar(processo)
