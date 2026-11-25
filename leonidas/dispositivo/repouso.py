"""Tela de repouso do ESP32: manda data, hora e temperatura a cada minuto."""
import logging
import threading
import time
from datetime import datetime

log = logging.getLogger(__name__)

DIAS = ("seg", "ter", "qua", "qui", "sex", "sab", "dom")
INTERVALO_TEMPERATURA_S = 600.0  # o clima não muda a cada minuto
NOVA_TENTATIVA_S = 60.0          # se a rede falhou


def formatar_data(agora: datetime) -> str:
    return f"{DIAS[agora.weekday()]} {agora.day:02d}/{agora.month:02d}"


def formatar_hora(agora: datetime) -> str:
    return f"{agora.hour:02d}:{agora.minute:02d}"


def temperatura_do_clima():
    """Temperatura atual (inteiro) pelo Open-Meteo, ou None se a rede falhar."""
    from leonidas import configuracao
    from leonidas.integracoes import clima

    ajustes = configuracao.atual()
    try:
        tempo = clima.buscar(
            ajustes.valor("clima.latitude"),
            ajustes.valor("clima.longitude"),
            ajustes.valor("clima.timeout_s"),
        )
    except clima.ErroClima:
        return None
    return round(tempo.temperatura)


class Repouso:
    def __init__(self, display, temperatura, agora=datetime.now,
                 relogio=time.monotonic):
        self._display = display
        self._temperatura = temperatura
        self._agora = agora
        self._relogio = relogio
        self._temp = None
        self._proxima_busca = 0.0
        self._parar = threading.Event()

    def atualizar(self):
        """Manda data, hora e temperatura agora."""
        agora = self._agora()
        self._atualizar_temperatura()
        temp = "" if self._temp is None else str(self._temp)
        self._display.repouso(formatar_data(agora), formatar_hora(agora), temp)

    def _atualizar_temperatura(self):
        if self._relogio() < self._proxima_busca:
            return
        valor = self._temperatura()
        espera = INTERVALO_TEMPERATURA_S if valor is not None else NOVA_TENTATIVA_S
        self._proxima_busca = self._relogio() + espera
        if valor is not None:  # se falhar, mantém a última temperatura
            self._temp = valor

    def iniciar(self):
        threading.Thread(target=self._rodar, name="repouso", daemon=True).start()

    def parar(self):
        self._parar.set()

    def _rodar(self):
        while not self._parar.is_set():
            try:
                self.atualizar()
            except Exception:
                log.exception("Repouso: falha ao atualizar")
            agora = self._agora()
            # acorda na virada do minuto, para a hora não ficar atrasada
            self._parar.wait(60.5 - agora.second - agora.microsecond / 1e6)