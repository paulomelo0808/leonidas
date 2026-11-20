"""Correções aprendidas: pares "o que o Whisper ouviu" -> "o que você quis dizer"."""
import sqlite3
import time

MINIMO_VEZES = 2  # quantas vezes o par precisa se repetir antes de valer


def aprender(con: sqlite3.Connection, errado: str, certo: str, agora: float | None = None,
             exemplo: str | None = None) -> int:
    """Soma uma ocorrência do par e devolve quantas já são.

    `errado` e `certo` são as frases normalizadas (identificam o par); `exemplo` é a frase
    certa como foi dita, que é a que o Leo vai executar (padrão: o próprio `certo`).
    """
    momento = time.time() if agora is None else agora
    frase = certo if exemplo is None else exemplo
    with con:
        con.execute(
            "INSERT INTO correcoes (errado, certo, vezes, primeira_vez, ultima_vez, exemplo) "
            "VALUES (?, ?, 1, ?, ?, ?) "
            "ON CONFLICT(errado, certo) DO UPDATE SET "
            "vezes = vezes + 1, ultima_vez = excluded.ultima_vez, exemplo = excluded.exemplo",
            (errado, certo, momento, momento, frase),
        )
    linha = con.execute(
        "SELECT vezes FROM correcoes WHERE errado = ? AND certo = ?", (errado, certo)
    ).fetchone()
    return linha["vezes"]


def buscar(con: sqlite3.Connection, errado: str, minimo_vezes: int = MINIMO_VEZES) -> str | None:
    """A frase a executar no lugar de `errado`: a do par mais repetido (no empate, o mais recente)."""
    linha = con.execute(
        "SELECT COALESCE(NULLIF(exemplo, ''), certo) AS frase FROM correcoes "
        "WHERE errado = ? AND vezes >= ? ORDER BY vezes DESC, ultima_vez DESC LIMIT 1",
        (errado, minimo_vezes),
    ).fetchone()
    return None if linha is None else linha["frase"]


def tabela(con: sqlite3.Connection, minimo_vezes: int = MINIMO_VEZES) -> dict[str, str]:
    """Todas as correções que já valem, uma por frase errada."""
    linhas = con.execute(
        "SELECT errado, COALESCE(NULLIF(exemplo, ''), certo) AS frase FROM correcoes "
        "WHERE vezes >= ? ORDER BY vezes ASC, ultima_vez ASC",
        (minimo_vezes,),
    )
    return {linha["errado"]: linha["frase"] for linha in linhas}  # o melhor fica por último


def esquecer(con: sqlite3.Connection, errado: str) -> int:
    with con:
        cursor = con.execute("DELETE FROM correcoes WHERE errado = ?", (errado,))
    return cursor.rowcount