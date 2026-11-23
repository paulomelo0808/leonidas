"""Open-Meteo: busca o tempo e monta frases curtas para o Leo falar.

Sem chave de API. A rede é injetada em `buscar`, para os testes não saírem da máquina.
"""
import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable

URL = "https://api.open-meteo.com/v1/forecast"
_ATUAL = "temperature_2m,apparent_temperature,weather_code"
_DIARIO = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"

_CODIGOS = {
    0: "céu limpo",
    1: "céu quase limpo",
    2: "parcialmente nublado",
    3: "nublado",
    45: "neblina",
    48: "neblina",
    51: "garoa fraca",
    53: "garoa",
    55: "garoa forte",
    56: "garoa congelante",
    57: "garoa congelante",
    61: "chuva fraca",
    63: "chuva moderada",
    65: "chuva forte",
    66: "chuva congelante",
    67: "chuva congelante",
    71: "neve fraca",
    73: "neve",
    75: "neve forte",
    77: "grãos de neve",
    80: "pancadas de chuva fracas",
    81: "pancadas de chuva",
    82: "pancadas de chuva fortes",
    85: "pancadas de neve",
    86: "pancadas de neve",
    95: "trovoada",
    96: "trovoada com granizo",
    99: "trovoada com granizo",
}


class ErroClima(Exception):
    """Falha ao consultar ou entender a resposta do Open-Meteo."""


@dataclass(frozen=True)
class Dia:
    codigo: int
    maxima: float
    minima: float
    chuva: int | None  # chance de chuva em %, se o serviço informar


@dataclass(frozen=True)
class Tempo:
    temperatura: float
    sensacao: float
    codigo: int
    dias: tuple[Dia, ...]  # [0] é hoje, [1] é amanhã


def montar_url(latitude: float, longitude: float) -> str:
    consulta = urllib.parse.urlencode(
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": _ATUAL,
            "daily": _DIARIO,
            "timezone": "auto",
            "forecast_days": 2,
        },
        safe=",",
    )
    return f"{URL}?{consulta}"


def _abrir(url: str, timeout: float) -> bytes:
    pedido = urllib.request.Request(url, headers={"User-Agent": "leonidas"})
    with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
        return resposta.read()


def _chuva(valor) -> int | None:
    return None if valor is None else int(round(float(valor)))


def interpretar(dados: dict) -> Tempo:
    atual = dados["current"]
    diario = dados["daily"]
    dias = tuple(
        Dia(
            codigo=int(diario["weather_code"][i]),
            maxima=float(diario["temperature_2m_max"][i]),
            minima=float(diario["temperature_2m_min"][i]),
            chuva=_chuva(diario["precipitation_probability_max"][i]),
        )
        for i in range(len(diario["time"]))
    )
    if not dias:
        raise KeyError("daily vazio")
    return Tempo(
        temperatura=float(atual["temperature_2m"]),
        sensacao=float(atual["apparent_temperature"]),
        codigo=int(atual["weather_code"]),
        dias=dias,
    )


def buscar(
    latitude: float,
    longitude: float,
    timeout: float = 8.0,
    abrir: Callable[[str, float], bytes] = _abrir,
) -> Tempo:
    try:
        bruto = abrir(montar_url(latitude, longitude), timeout)
        return interpretar(json.loads(bruto))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as erro:
        raise ErroClima(str(erro)) from erro


def descricao(codigo: int) -> str:
    return _CODIGOS.get(codigo, "tempo indefinido")


def _graus(valor: float) -> str:
    n = round(valor)
    return f"{n} grau" if abs(n) == 1 else f"{n} graus"


def falar_agora(tempo: Tempo) -> str:
    frase = f"Agora faz {_graus(tempo.temperatura)}, {descricao(tempo.codigo)}."
    if abs(round(tempo.sensacao) - round(tempo.temperatura)) >= 3:
        frase += f" Sensação de {_graus(tempo.sensacao)}."
    return frase


def falar_dia(dia: Dia, rotulo: str) -> str:
    frase = (
        f"{rotulo}: máxima de {round(dia.maxima)} e mínima de {_graus(dia.minima)}, "
        f"{descricao(dia.codigo)}"
    )
    if dia.chuva is not None:
        frase += f", com {dia.chuva} por cento de chance de chuva"
    return frase + "."


def falar_chuva(dia: Dia, rotulo: str) -> str:
    if dia.chuva is None:
        return f"Não consegui a chance de chuva de {rotulo.lower()}."
    if dia.chuva < 20:
        return f"{rotulo} não deve chover, a chance é de {dia.chuva} por cento."
    if dia.chuva < 50:
        return f"{rotulo} a chance de chuva é de {dia.chuva} por cento."
    return f"{rotulo} deve chover, a chance é de {dia.chuva} por cento. Leve o guarda-chuva."