import time
from dataclasses import dataclass
from typing import Callable

from leonidas.texto import normalizar

VALIDADE = 15.0  # segundos que a pergunta continua valendo
REPETICOES = 1  # quantas vezes repetir a pergunta se a resposta não for entendida
REPETIR = "Não entendi. Diga sim ou não."

SIM = {"sim", "confirma", "confirmo", "pode", "claro", "positivo"}
NAO = {"nao", "cancela", "cancelar", "deixa", "para", "negativo"}
# Em pergunta aberta, "para o Biovox" é resposta, não cancelamento.
CANCELA = NAO - {"para"}


@dataclass(frozen=True)
class Confirmacao:
    pergunta: str
    acao: Callable[[], str]
    aceita: frozenset = frozenset()  # palavras que só nesta pergunta valem como sim


@dataclass(frozen=True)
class Pergunta:
    """Pergunta aberta (ex.: "De qual projeto?"): a próxima fala é a resposta.

    resposta recebe a fala e devolve o texto final, ou None se não entendeu.
    """

    pergunta: str
    resposta: Callable[[str], str | None]


def _primeira(texto: str) -> str:
    palavras = normalizar(texto).split()
    return palavras[0] if palavras else ""


def _classificar(texto: str) -> str | None:
    primeira = _primeira(texto)
    if primeira in NAO:
        return "nao"
    if primeira in SIM:
        return "sim"
    return None


class Gerente:
    def __init__(self, validade: float = VALIDADE, relogio=time.monotonic):
        self._validade = validade
        self._relogio = relogio
        self._pendente: Confirmacao | Pergunta | None = None
        self._desde = 0.0
        self._repetidas = 0

    def registrar(self, pendente: Confirmacao | Pergunta) -> None:
        self._pendente = pendente
        self._desde = self._relogio()
        self._repetidas = 0

    def _pendencia_valida(self) -> Confirmacao | Pergunta | None:
        pendente = self._pendente
        if pendente and self._relogio() - self._desde > self._validade:
            self._pendente = None
            return None
        return pendente

    def _repetir(self, texto: str) -> str:
        if self._repetidas < REPETICOES:
            self._repetidas += 1
            self._desde = self._relogio()
            return texto
        self._pendente = None
        return "Cancelado."

    def aguardando(self) -> bool:
        """True se há confirmação ou pergunta pendente e ainda válida."""
        return self._pendencia_valida() is not None

    def _resolver_pergunta(
        self, pendente: Pergunta, texto: str, e_comando: Callable[[str], bool]
    ) -> str | None:
        if _primeira(texto) in CANCELA:
            self._pendente = None
            return "Cancelado."
        if e_comando(texto):
            self._pendente = None
            return None
        final = pendente.resposta(texto)
        if final is not None:
            self._pendente = None
            return final
        return self._repetir(f"Não entendi. {pendente.pergunta}")

    def resolver(
        self, texto: str, e_comando: Callable[[str], bool] = lambda _texto: True
    ) -> str | None:
        """Resposta se o texto tratou a pendência; None se o texto é um comando novo.

        Se a resposta não é a esperada e também não é um comando conhecido (provável
        erro do reconhecimento de voz), a pergunta é repetida antes de desistir.
        """
        pendente = self._pendencia_valida()
        if pendente is None:
            return None
        if isinstance(pendente, Pergunta):
            return self._resolver_pergunta(pendente, texto, e_comando)
        resposta = _classificar(texto)
        if resposta == "sim" or _primeira(texto) in pendente.aceita:
            self._pendente = None
            return pendente.acao()
        if resposta == "nao":
            self._pendente = None
            return "Cancelado."
        if e_comando(texto):
            self._pendente = None
            return None
        return self._repetir(REPETIR)
