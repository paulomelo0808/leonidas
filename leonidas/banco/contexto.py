"""Contexto com validade: pares chave/valor que sobrevivem ao reinício do Leo."""
import json
import logging
import sqlite3
import time

log = logging.getLogger(__name__)


def gravar(con: sqlite3.Connection, chave: str, valor: str,
           validade_s: float | None = None, agora: float | None = None) -> None:
    """Sem validade_s, o valor não expira."""
    momento = time.time() if agora is None else agora
    expira_em = None if validade_s is None else momento + validade_s
    with con:
        con.execute(
            "INSERT INTO contexto (chave, valor, atualizado_em, expira_em) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor, "
            "atualizado_em = excluded.atualizado_em, expira_em = excluded.expira_em",
            (chave, valor, momento, expira_em),
        )


def ler(con: sqlite3.Connection, chave: str, agora: float | None = None) -> str | None:
    """O valor, ou None se não existir ou já tiver vencido."""
    momento = time.time() if agora is None else agora
    linha = con.execute(
        "SELECT valor FROM contexto WHERE chave = ? AND (expira_em IS NULL OR expira_em > ?)",
        (chave, momento),
    ).fetchone()
    return None if linha is None else linha["valor"]


def apagar(con: sqlite3.Connection, chave: str) -> None:
    with con:
        con.execute("DELETE FROM contexto WHERE chave = ?", (chave,))


def limpar_vencidos(con: sqlite3.Connection, agora: float | None = None) -> int:
    momento = time.time() if agora is None else agora
    with con:
        cursor = con.execute(
            "DELETE FROM contexto WHERE expira_em IS NOT NULL AND expira_em <= ?", (momento,)
        )
    return cursor.rowcount


def gravar_json(con, chave: str, objeto, validade_s: float | None = None,
                agora: float | None = None) -> None:
    gravar(con, chave, json.dumps(objeto, ensure_ascii=False), validade_s, agora)


def ler_json(con, chave: str, padrao=None, agora: float | None = None):
    texto = ler(con, chave, agora)
    if texto is None:
        return padrao
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        log.warning("contexto: %s tem um valor que não é JSON; usando o padrão", chave)
        return padrao