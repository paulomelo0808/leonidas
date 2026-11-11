"""Memória de curto prazo do anotador: último projeto citado e última linha gravada."""
import time
from dataclasses import dataclass
from pathlib import Path

VALIDADE_S = 30 * 60


@dataclass(frozen=True)
class Gravacao:
    caminho: Path
    linha: str


class Caderno:
    def __init__(self, relogio=time.monotonic, validade: float = VALIDADE_S):
        self._relogio = relogio
        self._validade = validade
        self._projeto: str | None = None
        self._quando = 0.0
        self._ultima: Gravacao | None = None

    def projeto_atual(self) -> str | None:
        if self._projeto and self._relogio() - self._quando <= self._validade:
            return self._projeto
        return None

    def registrar(self, projeto: str | None, gravacao: Gravacao) -> None:
        if projeto:
            self._projeto = projeto
            self._quando = self._relogio()
        self._ultima = gravacao

    def ultima(self) -> Gravacao | None:
        return self._ultima

    def esquecer_ultima(self) -> None:
        self._ultima = None
