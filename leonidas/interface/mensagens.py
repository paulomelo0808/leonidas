"""Formato das mensagens entre o Leo e a interface: JSON com versão, tipo e hora."""
import json
from datetime import datetime

VERSAO = 1
COMANDO_MAXIMO = 200


def montar(tipo: str, **campos) -> str:
    agora = datetime.now().astimezone().isoformat(timespec="seconds")
    return json.dumps({"v": VERSAO, "tipo": tipo, "ts": agora, **campos}, ensure_ascii=False)


def _ler(texto, tipo: str) -> dict:
    """Os campos de uma mensagem bem formada desse tipo, ou um dicionário vazio."""
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError, RecursionError):
        return {}
    if not isinstance(dados, dict):
        return {}
    return dados if dados.get("v") == VERSAO and dados.get("tipo") == tipo else {}


def token_recebido(texto) -> str | None:
    """O token de uma mensagem `autenticar` bem formada, ou None."""
    token = _ler(texto, "autenticar").get("token")
    return token if isinstance(token, str) else None


def ler(texto, tipo: str) -> dict:
    return _ler(texto, tipo)


def pede_painel(texto) -> bool:
    return bool(_ler(texto, "painel"))


def comando_recebido(texto) -> str | None:
    """A frase de uma mensagem `comando` bem formada, ou None."""
    frase = _ler(texto, "comando").get("texto")
    if not isinstance(frase, str):
        return None
    frase = frase.strip()
    return frase if 0 < len(frase) <= COMANDO_MAXIMO else None
