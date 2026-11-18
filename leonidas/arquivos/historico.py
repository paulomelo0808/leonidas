"""Histórico das últimas ações com arquivos, para o "desfazer"."""

import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable

TEMPO = 1800.0  # segundos (30 minutos) até uma ação deixar de poder ser desfeita
MAXIMO = 10  # ações lembradas


@dataclass(frozen=True)
class Entrada:
    pergunta: str  # o que o desfazer vai fazer, já como pergunta
    sucesso: str  # o que dizer depois de desfeito
    desfazer: Callable[[], None]  # levanta ErroAcao se não der mais


class Grupo:
    """Várias ações que se desfazem de uma vez (o lote)."""

    def __init__(self):
        self.entradas: list[Entrada] = []
        self.pergunta: str | None = None
        self.sucesso: str | None = None

    def descrever(self, pergunta: str, sucesso: str) -> None:
        self.pergunta, self.sucesso = pergunta, sucesso


def _juntar(grupo: Grupo) -> Entrada | None:
    entradas = grupo.entradas
    if not entradas:
        return None
    if len(entradas) == 1 and grupo.pergunta is None:
        return entradas[0]

    def desfazer() -> None:
        from leonidas.arquivos.acoes import ErroAcao  # import tardio: acoes usa este módulo

        falhas = 0
        for entrada in reversed(entradas):
            try:
                entrada.desfazer()
            except ErroAcao:
                falhas += 1
        if falhas:
            raise ErroAcao(
                f"Desfiz {len(entradas) - falhas} de {len(entradas)}; {falhas} não deu."
            )

    return Entrada(
        grupo.pergunta or f"Desfazer as {len(entradas)} últimas ações?",
        grupo.sucesso or "Desfeito.",
        desfazer,
    )


class Historico:
    def __init__(self, relogio=time.monotonic):
        self._relogio = relogio
        self._itens: list[tuple[float, Entrada]] = []
        self._grupos: list[Grupo] = []
        self._pausas = 0

    def registrar(self, entrada: Entrada) -> None:
        if self._pausas:
            return
        if self._grupos:
            self._grupos[-1].entradas.append(entrada)
            return
        self._itens.append((self._relogio(), entrada))
        del self._itens[:-MAXIMO]

    def ultima(self) -> Entrada | None:
        agora = self._relogio()
        self._itens = [(t, e) for t, e in self._itens if agora - t <= TEMPO]
        return self._itens[-1][1] if self._itens else None

    def retirar(self, entrada: Entrada) -> None:
        self._itens = [(t, e) for t, e in self._itens if e is not entrada]

    @contextmanager
    def pausado(self):
        """Dentro dele nada é registrado: é o próprio desfazer que está agindo."""
        self._pausas += 1
        try:
            yield
        finally:
            self._pausas -= 1

    @contextmanager
    def agrupar(self):
        """Tudo que for registrado dentro vira uma só entrada (um só desfazer)."""
        grupo = Grupo()
        self._grupos.append(grupo)
        try:
            yield grupo
        finally:
            self._grupos.pop()
        entrada = _juntar(grupo)
        if entrada is not None:
            self.registrar(entrada)


# Quem usa deve escrever historico.HISTORICO (sem importar o objeto direto),
# para os testes poderem trocá-lo por um novo.
HISTORICO = Historico()