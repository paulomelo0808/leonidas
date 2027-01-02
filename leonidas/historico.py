"""Histórico de comandos: grava eventos no banco, aprende correções e responde consultas."""
import logging
import threading
import time

from leonidas import aprendizado, banco, configuracao
from leonidas.banco import conversas, correcoes, eventos
from leonidas.composto import dividir
from leonidas.router import interpretar
from leonidas.texto import normalizar

INTERVALO_PODA_S = 24 * 3600

log = logging.getLogger(__name__)

_instalado = None  # o Historico ligado pelo ponto de entrada; None = desligado


def usar(historico) -> None:
    global _instalado
    _instalado = historico


def instalado():
    return _instalado


def _skills(texto: str) -> set[str]:
    pedidos = dividir(texto)
    intencoes = [i for _, i in pedidos] if pedidos else [interpretar(texto)]
    return {i.skill for i in intencoes if i is not None}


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
        self._podar_se_preciso(con, dias, agora)
        if dias == 0:
            return  # histórico desligado: não grava nem aprende
        ouvido = aprendizado.TEXTO_LIVRE.get(skill, ouvido)  # o que é ditado não vai para o banco
        eventos.registrar(con, ouvido, skill, sucesso, duracao_ms, agora)
        self._aprender(con, aprendizado.Evento(ouvido, skill, sucesso, agora), agora)

    def _podar_se_preciso(self, con, dias: int, agora: float) -> None:
        if agora - self._ultima_poda >= INTERVALO_PODA_S:
            eventos.podar(con, dias, agora)
            conversas.podar(con, dias, agora)
            self._ultima_poda = agora

    def ultimas_conversas(self, limite: int = 50) -> list[dict]:
        """As mais recentes, da mais antiga para a mais nova, para o balão do site."""
        try:
            dias = configuracao.atual().valor("seguranca.retencao_dias")
            con = self._conexao()
            self._podar_se_preciso(con, dias, self._relogio())
            if dias == 0:
                return []
            return [dict(linha) for linha in reversed(conversas.listar(con, limite=limite))]
        except Exception:  # sem o histórico o Leo liga do mesmo jeito
            log.exception("Falha ao carregar as conversas anteriores")
            return []

    def guardar_conversa(self, origem: str, pedido: str, resposta: str) -> int | None:
        """Grava pedido e resposta, sem o que foi ditado nem os compromissos."""
        dias = configuracao.atual().valor("seguranca.retencao_dias")
        agora = self._relogio()
        con = self._conexao()
        self._podar_se_preciso(con, dias, agora)
        if dias == 0:
            return
        pedido, resposta = self._resguardar(pedido, resposta)
        return conversas.guardar(con, origem, pedido, resposta, agora)

    def _resguardar(self, pedido: str, resposta: str) -> tuple[str, str]:
        # A frase pode ter sido trocada por uma correção aprendida antes de rodar.
        skills = _skills(pedido) | _skills(self.corrigir(pedido) or "")
        # "Anotei em..." também vem depois de "De qual projeto?", quando o pedido é só o nome.
        if "anotar" in skills or resposta.startswith("Anotei "):
            rotulo = aprendizado.TEXTO_LIVRE["anotar"]
            return (rotulo if "anotar" in skills else pedido), "Anotação tratada."
        if "eco" in skills:
            return aprendizado.TEXTO_LIVRE["eco"], "Repeti."
        if "agenda" in skills:
            return pedido, "Consultei a agenda."
        return pedido, resposta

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