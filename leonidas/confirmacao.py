import time
from dataclasses import dataclass
from typing import Callable

from leonidas.texto import normalizar

VALIDADE = 15.0  # segundos que a pergunta continua valendo
REPETICOES = 1  # quantas vezes repetir a pergunta se a resposta não for sim/não
REPETIR = "Não entendi. Diga sim ou não."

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
        self._repetidas = 0

    def registrar(self, confirmacao: Confirmacao) -> None:
        self._pendente = confirmacao
        self._desde = self._relogio()
        self._repetidas = 0

    def _pendencia_valida(self) -> Confirmacao | None:
        pendente = self._pendente
        if pendente and self._relogio() - self._desde > self._validade:
            self._pendente = None
            return None
        return pendente

    def resolver(
        self, texto: str, e_comando: Callable[[str], bool] = lambda _texto: True
    ) -> str | None:
        """Resposta se o texto tratou a pendência; None se o texto é um comando novo.

        Se a resposta não é sim/não e também não é um comando conhecido (provável
        erro do reconhecimento de voz), a pergunta é repetida antes de desistir.
        """
        pendente = self._pendencia_valida()
        if pendente is None:
            return None
        resposta = _classificar(texto)
        if resposta == "sim":
            self._pendente = None
            return pendente.acao()
        if resposta == "nao":
            self._pendente = None
            return "Cancelado."
        if e_comando(texto):
            self._pendente = None
            return None
        if self._repetidas < REPETICOES:
            self._repetidas += 1
            self._desde = self._relogio()
            return REPETIR
        self._pendente = None
        return "Cancelado."
