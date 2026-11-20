"""Memória de curto prazo do anotador: último projeto citado e última linha gravada."""
import time
from dataclasses import dataclass
from pathlib import Path

from leonidas import configuracao
from leonidas.banco import armazem as _armazens

CHAVE_PROJETO = "caderno.projeto"
CHAVE_ULTIMA = "caderno.ultima"


@dataclass(frozen=True)
class Gravacao:
    caminho: Path
    linha: str


class Caderno:
    def __init__(self, relogio=time.monotonic, validade: float | None = None,
                 armazem=None, epoca=time.time):
        self._relogio = relogio
        self._validade_fixa = validade
        self._armazem = armazem
        self._epoca = epoca  # relógio de parede: o monotônico zera quando o Leo reinicia
        self._carregado = False
        self._projeto: str | None = None
        self._quando = 0.0
        self._ultima: Gravacao | None = None

    @property
    def _validade(self) -> float:
        """A validade dada na criação (usada nos testes) ou a do config."""
        if self._validade_fixa is not None:
            return self._validade_fixa
        return configuracao.atual().valor("sessao.validade_caderno_s")    

    def _guardado(self):
        """Onde o caderno persiste, ou None (a memória só vale enquanto o Leo roda)."""
        return self._armazem if self._armazem is not None else _armazens.padrao()

    def _carregar(self) -> None:
        guardado = self._guardado()
        if guardado is None or self._carregado:
            return
        self._carregado = True
        dados = guardado.ler(CHAVE_PROJETO)
        try:
            projeto = dados["projeto"]
            idade = max(0.0, self._epoca() - float(dados["desde"]))
        except (KeyError, TypeError, ValueError):
            projeto = None
        if isinstance(projeto, str) and projeto and idade <= self._validade and not self._projeto:
            self._projeto = projeto
            self._quando = self._relogio() - idade
        dados = guardado.ler(CHAVE_ULTIMA)
        try:
            gravacao = Gravacao(Path(dados["caminho"]), str(dados["linha"]))
        except (KeyError, TypeError):
            gravacao = None
        if gravacao is not None and self._ultima is None:
            self._ultima = gravacao

    def projeto_atual(self) -> str | None:
        self._carregar()
        if self._projeto and self._relogio() - self._quando <= self._validade:
            return self._projeto
        return None

    def registrar(self, projeto: str | None, gravacao: Gravacao) -> None:
        self._carregar()
        guardado = self._guardado()
        if projeto:
            self._projeto = projeto
            self._quando = self._relogio()
            if guardado is not None:
                guardado.gravar(CHAVE_PROJETO,
                                {"projeto": projeto, "desde": self._epoca()}, self._validade)
        self._ultima = gravacao
        if guardado is not None:
            guardado.gravar(CHAVE_ULTIMA,
                            {"caminho": str(gravacao.caminho), "linha": gravacao.linha},
                            self._validade)

    def ultima(self) -> Gravacao | None:
        self._carregar()
        return self._ultima

    def esquecer_ultima(self) -> None:
        self._ultima = None
        guardado = self._guardado()
        if guardado is not None:
            guardado.apagar(CHAVE_ULTIMA)