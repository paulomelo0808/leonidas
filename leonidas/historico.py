"""Histórico de comandos: grava eventos no banco, aprende correções e responde consultas."""
import threading
import time

from leonidas import aprendizado, banco, configuracao
from leonidas.banco import correcoes, eventos
from leonidas.texto import normalizar

INTERVALO_PODA_S = 24 * 3600

_instalado = None  # o Historico ligado pelo ponto de entrada; None = desligado


def usar(historico) -> None:
    global _instalado
    _instalado = historico


def instalado():
    return _instalado


class Historico:
    def __init__(self, abrir=banco.abrir, relogio=time.time):
        self._abrir = abrir
        self._relogio = relogio
        self._local = threading.local()  # uma conexão por thread
        self._ultima_poda = 0.0
        self._anterior: aprendizado.Evento | None = None

    def _conexao(self):
        con = getattr(self._local, "con", None)
        if con is None:
            con = self._local.con = self._abrir()
        return con

    def ligado(self) -> bool:
        return configuracao.atual().valor("seguranca.retencao_dias") > 0

    def registrar(self, ouvido: str, skill: str | None, sucesso: bool,
                  duracao_ms: int | None) -> None:
        dias = configuracao.atual().valor("seguranca.retencao_dias")
        agora = self._relogio()
        con = self._conexao()
        if agora - self._ultima_poda >= INTERVALO_PODA_S:
            eventos.podar(con, dias, agora)
            self._ultima_poda = agora
        if dias == 0:
            return  # histórico desligado: não grava nem aprende
        ouvido = aprendizado.TEXTO_LIVRE.get(skill, ouvido)  # o que é ditado não vai para o banco
        eventos.registrar(con, ouvido, skill, sucesso, duracao_ms, agora)
        self._aprender(con, aprendizado.Evento(ouvido, skill, sucesso, agora), agora)

    def _aprender(self, con, atual: aprendizado.Evento, agora: float) -> None:
        anterior, self._anterior = self._anterior, atual
        par = aprendizado.deduzir(anterior, atual)
        if par:
            correcoes.aprender(con, par[0], par[1], agora, exemplo=atual.ouvido.strip())

    # consultas (usadas pelas skills de voz)
    def ultimos_erros(self, limite: int = 3):
        return eventos.erros(self._conexao(), limite)

    def resumo_do_dia(self, inicio: float) -> tuple[int, int]:
        return eventos.resumo_desde(self._conexao(), inicio)

    def pedidos_do_dia(self, inicio: float, limite: int = 3):
        return eventos.desde(self._conexao(), inicio, limite)

    def correcoes_aprendidas(self) -> dict[str, str]:
        return correcoes.tabela(self._conexao())


    def corrigir(self, ouvido: str) -> str | None:
        """A frase a executar no lugar de `ouvido`, se esse erro já foi aprendido."""
        if not self.ligado():
            return None
        return correcoes.buscar(self._conexao(), normalizar(ouvido))