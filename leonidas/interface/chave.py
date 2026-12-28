"""Token da interface: criado no primeiro uso, legível só pelo dono.

Uso: .venv/bin/python -m leonidas.interface.chave   (mostra o token)
"""
import os
import secrets
from pathlib import Path

TAMANHO_MINIMO = 32


def arquivo_padrao() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "leonidas" / "interface.token"


def obter(arquivo: Path | None = None) -> str:
    """Lê o token; cria um novo se o arquivo não existir ou estiver curto demais."""
    arquivo = arquivo_padrao() if arquivo is None else arquivo
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    try:
        atual = arquivo.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        atual = ""
    if len(atual) >= TAMANHO_MINIMO:
        arquivo.chmod(0o600)
        return atual
    novo = secrets.token_urlsafe(32)
    descritor = os.open(arquivo, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "w", encoding="utf-8") as aberto:
        os.fchmod(aberto.fileno(), 0o600)
        aberto.write(novo + "\n")
    return novo


if __name__ == "__main__":
    print(obter())
