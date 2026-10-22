import time
from dataclasses import dataclass
from typing import Callable

from leonidas.texto import normalizar

VALIDADE = 15.0  # segundos que a pergunta continua valendo

SIM = {"sim", "confirma", "confirmo", "pode", "claro", "positivo"}
NAO = {"nao", "cancela", "cancelar", "deixa", "para", "negativo"}


@dataclass(frozen=True)
class Confirmacao:
    pergunta: str
    acao: Callable[[], str]


def _classificar(texto: str) -> str | None:
    palavras = normalizar(texto).split()
    primeira = palavras[0] if palavras else ""
    if primeira in NAO:
        return "nao"
    if primeira in SIM:
        return "sim"
    return None


class Gerente:
    def __init__(self, validade: float = VALIDADE, relogio=time.monotonic):
        self._validade = validade
        self._relogio = relogio
        self._pendente: Confirmacao | None = None
        self._desde = 0.0

    def registrar(self, confirmacao: Confirmacao) -> None:
        self._pendente = confirmacao
        self._desde = self._relogio()

    def _retirar(self) -> Confirmacao | None:
        pendente, self._pendente = self._pendente, None
        if pendente and self._relogio() - self._desde > self._validade:
            return None
        return pendente

    def resolver(self, texto: str) -> str | None:
        """Resposta se o texto tratou a pendência; None se o texto é um comando novo."""
        pendente = self._retirar()
        if pendente is None:
            return None
        resposta = _classificar(texto)
        if resposta == "sim":
            return pendente.acao()
        if resposta == "nao":
            return "Cancelado."
        return None