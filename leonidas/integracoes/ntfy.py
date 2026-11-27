"""ntfy: manda avisos para o celular. A rede é injetada para os testes não saírem da máquina."""
import json
import urllib.request
from typing import Callable

SERVIDOR_PADRAO = "https://ntfy.sh"


class ErroNtfy(Exception):
    """Falha ao enviar o aviso."""


def montar_corpo(topico: str, mensagem: str, titulo: str | None, prioridade: int | None) -> bytes:
    corpo: dict = {"topic": topico, "message": mensagem}
    if titulo:
        corpo["title"] = titulo
    if prioridade is not None:
        corpo["priority"] = prioridade
    return json.dumps(corpo, ensure_ascii=False).encode("utf-8")


def _postar(url: str, corpo: bytes, timeout: float) -> None:
    pedido = urllib.request.Request(
        url,
        data=corpo,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "leonidas"},
    )
    with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
        resposta.read()


def enviar(
    mensagem: str,
    topico: str,
    titulo: str | None = None,
    prioridade: int | None = None,
    servidor: str = SERVIDOR_PADRAO,
    timeout: float = 8.0,
    postar: Callable[[str, bytes, float], None] = _postar,
) -> None:
    if not topico.strip() or not mensagem.strip():
        raise ErroNtfy("tópico e mensagem são obrigatórios")
    try:
        postar(servidor.rstrip("/"), montar_corpo(topico.strip(), mensagem, titulo, prioridade), timeout)
    except OSError as erro:
        raise ErroNtfy(str(erro)) from erro