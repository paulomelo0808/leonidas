"""Segredos (tópicos, chaves de API). Ficam fora do Git.

Ordem: variável LEONIDAS_SEGREDO_<NOME>, depois ~/.config/leonidas/segredos.toml.
Arquivo faltando ou quebrado nunca derruba o Leo: devolve None e avisa no log.
"""
import logging
import os
import tomllib
from pathlib import Path

log = logging.getLogger(__name__)
PREFIXO_AMBIENTE = "LEONIDAS_SEGREDO_"


def arquivo_padrao() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "leonidas" / "segredos.toml"


def _limpo(valor) -> str | None:
    if isinstance(valor, str) and valor.strip():
        return valor.strip()
    return None


def obter(nome: str, arquivo: Path | None = None, ambiente=None) -> str | None:
    ambiente = os.environ if ambiente is None else ambiente
    do_ambiente = _limpo(ambiente.get(PREFIXO_AMBIENTE + nome.upper()))
    if do_ambiente:
        return do_ambiente
    caminho = arquivo_padrao() if arquivo is None else arquivo
    try:
        with caminho.open("rb") as aberto:
            dados = tomllib.load(aberto)
        if caminho.stat().st_mode & 0o077:
            log.warning("segredos: %s é legível por outros usuários; use chmod 600", caminho)
    except FileNotFoundError:
        return None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as erro:
        log.warning("segredos: não consegui ler %s (%s)", caminho, erro)
        return None
    return _limpo(dados.get(nome))