"""Escuta contínua: um único arecord aberto, lido por um fio, com fila de blocos.

Abrir o arecord a cada turno perde o começo da fala e entrega um trecho inicial
de lixo (nível travado no máximo), então o microfone fica aberto o tempo todo.
"""
import queue
import threading
from collections.abc import Iterator

from leonidas.voz import microfone

BLOCO_S = 0.08  # 1280 amostras a 16 kHz, o que o openWakeWord espera
MAXIMO_BLOCOS = 1200  # cerca de 96 s; se ninguém ler, os mais antigos são descartados
ESPERA_FILA_S = 0.5


class Escuta:
    def __init__(
        self,
        taxa: int = microfone.TAXA_AUDIO,
        chunk_s: float = BLOCO_S,
        abrir=None,
        maximo_blocos: int = MAXIMO_BLOCOS,
    ):
        self._taxa = taxa
        self._chunk_s = chunk_s
        self._abrir = abrir
        self._fila: queue.Queue[bytes] = queue.Queue(maxsize=maximo_blocos)
        self._parar = threading.Event()
        self._terminou = threading.Event()
        self._erro: Exception | None = None
        self._fio: threading.Thread | None = None

    def iniciar(self) -> None:
        self._fio = threading.Thread(target=self._ler, daemon=True)
        self._fio.start()

    def parar(self) -> None:
        self._parar.set()
        if self._fio is not None:
            self._fio.join(timeout=2.0)

    def __enter__(self) -> "Escuta":
        self.iniciar()
        return self

    def __exit__(self, *_) -> None:
        self.parar()

    def esperar_fim(self, timeout: float = 2.0) -> bool:
        """Espera o fio de leitura terminar (só acontece se o áudio acabar ou falhar)."""
        return self._terminou.wait(timeout)

    def descartar(self) -> None:
        """Joga fora o áudio acumulado (por exemplo, a própria fala do assistente)."""
        while True:
            try:
                self._fila.get_nowait()
            except queue.Empty:
                return

    def blocos(self) -> Iterator[bytes]:
        """Entrega os blocos na ordem em que chegaram, esperando se for preciso."""
        while True:
            try:
                dados = self._fila.get(timeout=ESPERA_FILA_S)
            except queue.Empty:
                if self._terminou.is_set():
                    raise RuntimeError(
                        str(self._erro or "O fluxo de áudio do microfone terminou.")
                    )
                continue
            yield dados

    def _ler(self) -> None:
        argumentos = {"abrir": self._abrir} if self._abrir else {}
        try:
            with microfone.capturar(self._taxa, self._chunk_s, **argumentos) as blocos:
                for dados in blocos:
                    if self._parar.is_set():
                        break
                    self._colocar(dados)
        except Exception as erro:  # noqa: BLE001 - o consumidor recebe o erro
            self._erro = erro
        finally:
            self._terminou.set()

    def _colocar(self, dados: bytes) -> None:
        while True:
            try:
                self._fila.put_nowait(dados)
                return
            except queue.Full:
                try:
                    self._fila.get_nowait()
                except queue.Empty:
                    pass
