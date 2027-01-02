"""Clima e medidas do computador para a tela Início. Só leitura."""
import logging
import platform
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


def _temperatura() -> int | None:
    """A do processador, quando o sistema informa."""
    try:
        sensores = psutil.sensors_temperatures()
        for nome in ("coretemp", "k10temp", "zenpower", "cpu_thermal", "acpitz"):
            if sensores.get(nome):
                return round(sensores[nome][0].current)
    except (AttributeError, OSError):
        pass
    return None


def _maiores(limite: int = 3) -> list[dict]:
    """Os programas que mais usam memória, somando os processos de mesmo nome."""
    soma = {}
    for processo in psutil.process_iter(["name", "memory_info"]):
        nome, memoria = processo.info["name"], processo.info["memory_info"]
        if nome and memoria:
            soma[nome] = soma.get(nome, 0) + memoria.rss
    maiores = sorted(soma.items(), key=lambda item: item[1], reverse=True)[:limite]
    return [{"nome": nome[:30], "gb": round(bytes_ / 1024**3, 1)} for nome, bytes_ in maiores]


def _extras() -> dict:
    """Um dado que falha fica de fora, sem derrubar o cartão."""
    extras = {}
    consultas = {
        "sistema": lambda: platform.freedesktop_os_release().get("PRETTY_NAME"),
        "kernel": platform.release,
        "nucleos": psutil.cpu_count,
        "temperatura": _temperatura,
        "troca": lambda: round(psutil.swap_memory().percent),
        "bateria": lambda: round(b.percent) if (b := psutil.sensors_battery()) else None,
        "maiores": _maiores,
    }
    for nome, consultar in consultas.items():
        try:
            extras[nome] = consultar()
        except (AttributeError, OSError, psutil.Error):
            extras[nome] = None
    return extras


def _computador() -> dict | None:
    try:
        ram, disco = medidas.ram(), medidas.disco()
        return {
            "cpu": round(medidas.cpu()["percentual"]),
            "ram_usada": round(ram["usada"], 1), "ram_total": round(ram["total"], 1),
            "disco_livre": round(disco["livre"]), "disco_total": round(disco["total"]),
            "ligado_s": int(time.time() - psutil.boot_time()),
            **_extras(),
        }
    except (OSError, psutil.Error):
        log.warning("Interface: não consegui medir o computador", exc_info=True)
        return None


def coletar() -> dict:
    return {"clima": _clima(), "pc": _computador()}
