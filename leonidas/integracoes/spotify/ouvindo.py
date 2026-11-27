"""Pausa o Spotify enquanto o Leo escuta e retoma depois, só se ele mesmo pausou."""
import logging
import threading

from leonidas.configuracao import leitor
from leonidas.integracoes.spotify import mpris

log = logging.getLogger(__name__)


def _habilitado() -> bool:
    return bool(leitor.atual().valor("spotify.pausar_ao_ouvir"))


class PausaAoOuvir:
    """Guarda se foi o Leo quem pausou a música, para só ele devolver o play."""

    def __init__(self, player=mpris, habilitado=_habilitado):
        self._player = player
        self._habilitado = habilitado
        self._pausou = False
        self._trava = threading.Lock()

    def ao_ativar(self) -> None:
        """Chamar quando o 'Ei Léo' ativar: pausa a música, se estiver tocando."""
        try:
            with self._trava:
                if not self._habilitado():
                    return
                if self._player.esta_tocando() and self._player.pausar():
                    self._pausou = True
        except Exception:  # a voz nunca pode cair por causa da música
            log.warning("Falha ao pausar o Spotify para ouvir.", exc_info=True)

    def ao_voltar(self) -> None:
        """Chamar quando o Leo volta a esperar o 'Ei Léo': devolve o play."""
        try:
            with self._trava:
                pausou, self._pausou = self._pausou, False
            # Se a pessoa já voltou a tocar por conta própria, não mexe.
            if pausou and not self._player.esta_tocando():
                self._player.retomar()
        except Exception:
            log.warning("Falha ao retomar o Spotify.", exc_info=True)

    def cancelar(self) -> bool:
        """Chamar quando a pessoa der um comando de reprodução por voz.

        Devolve True se o Leo tinha pausado a música (ela já está parada).
        """
        with self._trava:
            pausou, self._pausou = self._pausou, False
        return pausou


controle = PausaAoOuvir()