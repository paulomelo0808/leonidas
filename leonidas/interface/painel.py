"""Clima e medidas do computador para a tela Início. Só leitura."""
import logging
import time

import psutil

from leonidas.configuracao import leitor
from leonidas.integracoes import clima
from leonidas.status import medidas

log = logging.getLogger(__name__)

VALIDADE_CLIMA_S = 600
VALIDADE_FALHA_S = 60
_guardado = {"ate": 0.0, "valor": None}


def _clima(agora=time.monotonic) -> dict | None:
    """O tempo, consultado no máximo a cada 10 minutos."""
    if agora() < _guardado["ate"]:
        return _guardado["valor"]
    config = leitor.atual()
    try:
        tempo = clima.buscar(
            config.valor("clima.latitude"), config.valor("clima.longitude"),
            timeout=config.valor("clima.timeout_s"))
        hoje = tempo.dias[0]
        valor = {
            "temperatura": round(tempo.temperatura),
            "descricao": clima.descricao(tempo.codigo),
            "maxima": round(hoje.maxima), "minima": round(hoje.minima),
            "chuva": hoje.chuva,
        }
        validade = VALIDADE_CLIMA_S
    except clima.ErroClima:
        valor, validade = None, VALIDADE_FALHA_S
    _guardado.update(ate=agora() + validade, valor=valor)
    return valor


def _computador() -> dict | None:
    try:
        ram, disco = medidas.ram(), medidas.disco()
        return {
            "cpu": round(medidas.cpu()["percentual"]),
            "ram_usada": round(ram["usada"], 1), "ram_total": round(ram["total"], 1),
            "disco_livre": round(disco["livre"]), "disco_total": round(disco["total"]),
            "ligado_s": int(time.time() - psutil.boot_time()),
        }
    except (OSError, psutil.Error):
        log.warning("Interface: não consegui medir o computador", exc_info=True)
        return None


def coletar() -> dict:
    return {"clima": _clima(), "pc": _computador()}
