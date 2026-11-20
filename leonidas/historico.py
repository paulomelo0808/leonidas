"""Histórico de comandos: grava eventos no banco, respeitando a retenção configurada."""
import threading
import time

from leonidas import banco, configuracao
from leonidas.banco import eventos

INTERVALO_PODA_S = 24 * 3600


class Historico:
    def __init__(self, abrir=banco.abrir, relogio=time.time):
        self._abrir = abrir
        self._relogio = relogio
        self._local = threading.local()  # uma conexão por thread
        self._ultima_poda = 0.0

    def _conexao(self):
        con = getattr(self._local, "con", None)
        if con is None:
            con = self._local.con = self._abrir()
        return con

    def registrar(self, ouvido: str, skill: str | None, sucesso: bool,
                  duracao_ms: int | None) -> None:
        dias = configuracao.atual().valor("seguranca.retencao_dias")
        agora = self._relogio()
        con = self._conexao()
        if agora - self._ultima_poda >= INTERVALO_PODA_S:
            eventos.podar(con, dias, agora)
            self._ultima_poda = agora
        if dias == 0:
            return  # histórico desligado
        eventos.registrar(con, ouvido, skill, sucesso, duracao_ms, agora)