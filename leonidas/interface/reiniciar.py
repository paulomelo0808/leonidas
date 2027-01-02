"""Reinicia o serviço do Leo a pedido do site. O comando é fixo: nada vem da página."""
import logging
import subprocess

from leonidas.status.medidas import SERVICO_LEO

log = logging.getLogger(__name__)

# try-restart: rodando pelo terminal, não sobe um segundo Leo pelo serviço.
COMANDO = ["systemctl", "--user", "--no-block", "try-restart", SERVICO_LEO]


def pedir(rodar=subprocess.run) -> bool:
    try:
        rodar(COMANDO, check=True, timeout=5, capture_output=True)
    except (OSError, subprocess.SubprocessError):
        log.exception("Interface: falha ao reiniciar o Leo")
        return False
    return True
