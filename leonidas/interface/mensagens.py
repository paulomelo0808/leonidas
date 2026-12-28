"""Formato das mensagens entre o Leo e a interface: JSON com versão, tipo e hora."""
import json
from datetime import datetime

VERSAO = 1


def montar(tipo: str, **campos) -> str:
    agora = datetime.now().astimezone().isoformat(timespec="seconds")
    return json.dumps({"v": VERSAO, "tipo": tipo, "ts": agora, **campos}, ensure_ascii=False)


def token_recebido(texto) -> str | None:
    """O token de uma mensagem `autenticar` bem formada, ou None."""
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError, RecursionError):
        return None
    if not isinstance(dados, dict):
        return None
    if dados.get("v") != VERSAO or dados.get("tipo") != "autenticar":
        return None
    token = dados.get("token")
    return token if isinstance(token, str) else None
