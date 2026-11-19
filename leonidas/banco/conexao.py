"""Abre o banco SQLite do Leo, criando o arquivo e migrando o esquema."""
import os
import sqlite3
from pathlib import Path

from leonidas.banco.esquema import migrar

NOME_ARQUIVO = "leonidas.db"


def caminho_padrao() -> Path:
    return Path.home() / ".local/share/leonidas" / NOME_ARQUIVO


def _criar_arquivo_privado(caminho: Path) -> None:
    """Cria o arquivo só para o dono: o banco guarda o que foi falado."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(caminho, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    except FileExistsError:
        pass


def abrir(caminho: str | Path | None = None) -> sqlite3.Connection:
    """Uma conexão por thread: o sqlite3 não deixa compartilhar entre threads."""
    caminho = caminho_padrao() if caminho is None else Path(caminho)
    _criar_arquivo_privado(caminho)
    con = sqlite3.connect(caminho, isolation_level=None)  # a migração controla suas transações
    try:
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA busy_timeout = 5000")
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("PRAGMA journal_mode = WAL")
        migrar(con)
        con.isolation_level = ""  # depois disso, transações normais do sqlite3
    except BaseException:
        con.close()
        raise
    return con