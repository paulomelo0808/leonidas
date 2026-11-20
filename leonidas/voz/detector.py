"""Detector de início e fim de fala por nível (máquina de estados pura)."""
from collections import deque
from dataclasses import dataclass, field
from leonidas import configuracao


def _silencio_configurado() -> float:
    return configuracao.atual().valor("voz.silencio_para_parar_s")

def _espera_configurada() -> float:
    return configuracao.atual().valor("voz.espera_comando_s")

@dataclass(frozen=True)
class ParametrosFala:
    limiar: float
    chunk_s: float = 0.03
    silencio_para_parar_s: float = field(default_factory=_silencio_configurado)
    pre_roll_s: float = 0.3
    espera_s: float = field(default_factory=_espera_configurada)
    fala_maxima_s: float = 12.0


def _blocos(segundos: float, chunk_s: float) -> int:
    return max(1, round(segundos / chunk_s))


class DetectorFala:
    def __init__(self, parametros: ParametrosFala):
        p = parametros
        self._limiar = p.limiar
        self._max_silencio = _blocos(p.silencio_para_parar_s, p.chunk_s)
        self._max_espera = _blocos(p.espera_s, p.chunk_s)
        self._max_fala = _blocos(p.fala_maxima_s, p.chunk_s)
        self._pre = deque(maxlen=_blocos(p.pre_roll_s, p.chunk_s))
        self._audio: list[bytes] = []
        self._falando = False
        self._esperados = 0
        self._falados = 0
        self._silencio = 0

    @property
    def fala_detectada(self) -> bool:
        return self._falando

    def alimentar(self, dados: bytes, volume: float) -> bool:
        """Recebe um bloco e seu volume. Devolve True quando a captura deve parar."""
        if not self._falando:
            return self._aguardar(dados, volume)
        return self._acompanhar(dados, volume)

    def _aguardar(self, dados: bytes, volume: float) -> bool:
        self._pre.append(dados)
        self._esperados += 1
        if volume >= self._limiar:
            self._falando = True
            self._audio.extend(self._pre)
            self._falados = 1
            return False
        return self._esperados >= self._max_espera

    def _acompanhar(self, dados: bytes, volume: float) -> bool:
        self._audio.append(dados)
        self._falados += 1
        self._silencio = self._silencio + 1 if volume < self._limiar else 0
        return self._silencio >= self._max_silencio or self._falados >= self._max_fala

    def audio(self) -> bytes | None:
        """PCM da fala (com pré-roll), ou None se nada foi detectado."""
        return b"".join(self._audio) if self._falando else None
