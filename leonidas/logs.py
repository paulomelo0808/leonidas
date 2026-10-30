"""Log do assistente: no systemd, marca a prioridade para o journalctl -p err ver os erros."""
import logging
import os
import sys

FORMATO = "%(levelname)s %(name)s: %(message)s"
FORMATO_JOURNAL = "%(name)s: %(message)s"  # o nível vai no prefixo <N>


def _prioridade(nivel: int) -> str:
    if nivel >= logging.CRITICAL:
        return "<2>"
    if nivel >= logging.ERROR:
        return "<3>"
    if nivel >= logging.WARNING:
        return "<4>"
    if nivel >= logging.INFO:
        return "<6>"
    return "<7>"


class FormatadorJournal(logging.Formatter):
    """Prefixa cada linha com <N>, que o journald lê como a prioridade da mensagem."""

    def format(self, record: logging.LogRecord) -> str:
        prefixo = _prioridade(record.levelno)
        return "\n".join(prefixo + linha for linha in super().format(record).splitlines())


def _registrar_erro_fatal(tipo, valor, traceback) -> None:
    if issubclass(tipo, KeyboardInterrupt):
        sys.__excepthook__(tipo, valor, traceback)
        return
    logging.getLogger("leonidas").critical("Erro fatal", exc_info=(tipo, valor, traceback))


def configurar(nivel: int = logging.WARNING) -> None:
    handler = logging.StreamHandler()
    if os.environ.get("JOURNAL_STREAM"):
        handler.setFormatter(FormatadorJournal(FORMATO_JOURNAL))
    else:
        handler.setFormatter(logging.Formatter(FORMATO))
    logging.basicConfig(level=nivel, handlers=[handler])
    sys.excepthook = _registrar_erro_fatal