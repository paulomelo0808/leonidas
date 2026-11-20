"""Armazém de contexto: valores JSON com validade no banco, sem nunca derrubar quem usa."""
import logging
import threading
import time

from leonidas.banco import contexto
from leonidas.banco.conexao import abrir as abrir_banco

log = logging.getLogger(__name__)

INTERVALO_LIMPEZA_S = 24 * 3600

class Armazem:
    def __init__(self, abrir=abrir_banco, relogio=time.time):
        self._abrir = abrir
        self._relogio = relogio
        self._local = threading.local()  # uma conexão por thread
        self._ultima_limpeza = 0.0

    def _con(self):
        con = getattr(self._local, "con", None)
        if con is None:
            con = self._local.con = self._abrir()
        return con

    def ler(self, chave: str):
        try:
            return contexto.ler_json(self._con(), chave, agora=self._relogio())
        except Exception:
            log.exception("contexto: não consegui ler %s", chave)
            return None

    def gravar(self, chave: str, valor, validade_s: float | None = None) -> None:
        try:
            agora = self._relogio()
            contexto.gravar_json(self._con(), chave, valor, validade_s, agora)
            if agora - self._ultima_limpeza >= INTERVALO_LIMPEZA_S:
                self._ultima_limpeza = agora
                self.limpar_vencidos()
        except Exception:
            log.exception("contexto: não consegui gravar %s", chave)

    def apagar(self, chave: str) -> None:
        try:
            contexto.apagar(self._con(), chave)
        except Exception:
            log.exception("contexto: não consegui apagar %s", chave)

    def limpar_vencidos(self) -> int:
        try:
            return contexto.limpar_vencidos(self._con(), self._relogio())
        except Exception:
            log.exception("contexto: não consegui limpar os vencidos")
            return 0


_padrao: Armazem | None = None  # instalado pelo ponto de entrada; None = só memória do processo


def usar(armazem: Armazem | None) -> None:
    global _padrao
    _padrao = armazem


def padrao() -> Armazem | None:
    return _padrao