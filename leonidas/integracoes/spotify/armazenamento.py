"""Armazenamento local protegido dos tokens Spotify."""

import json
import os
import tempfile
from pathlib import Path


DIRETORIO = Path.home() / ".local" / "share" / "leonidas"
ARQUIVO_TOKENS = DIRETORIO / "spotify_tokens.json"


class ErroArmazenamentoSpotify(Exception):
    """Falha ao ler ou gravar tokens Spotify."""


def salvar(tokens: dict) -> None:
    """Grava os tokens com permissões restritas e substituição atômica."""
    if not isinstance(tokens, dict):
        raise ErroArmazenamentoSpotify("Formato de tokens inválido.")

    if not tokens.get("refresh_token"):
        raise ErroArmazenamentoSpotify("Refresh token ausente.")

    DIRETORIO.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(DIRETORIO, 0o700)

    temporario = None

    try:
        fd, temporario = tempfile.mkstemp(
            prefix=".spotify_tokens_",
            suffix=".tmp",
            dir=DIRETORIO,
        )

        with os.fdopen(fd, "w", encoding="utf-8") as arquivo:
            json.dump(tokens, arquivo, ensure_ascii=False)
            arquivo.flush()
            os.fsync(arquivo.fileno())

        os.chmod(temporario, 0o600)
        os.replace(temporario, ARQUIVO_TOKENS)
        temporario = None

    except OSError as erro:
        raise ErroArmazenamentoSpotify(str(erro)) from erro

    finally:
        if temporario and os.path.exists(temporario):
            os.unlink(temporario)


def carregar() -> dict | None:
    """Carrega os tokens. Retorna None quando ainda não há autorização."""
    if not ARQUIVO_TOKENS.exists():
        return None

    try:
        dados = json.loads(ARQUIVO_TOKENS.read_text(encoding="utf-8"))
    except (OSError, ValueError) as erro:
        raise ErroArmazenamentoSpotify(
            f"Não foi possível ler os tokens Spotify: {erro}"
        ) from erro

    if not isinstance(dados, dict) or not dados.get("refresh_token"):
        raise ErroArmazenamentoSpotify("Arquivo de tokens inválido.")

    return dados
