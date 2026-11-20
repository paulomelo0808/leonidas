"""Histórico de comandos: o que foi ouvido, qual skill atendeu, se deu certo e quanto demorou."""
import sqlite3
import time

SEGUNDOS_POR_DIA = 86400


def registrar(con: sqlite3.Connection, ouvido: str, skill: str | None, sucesso: bool,
              duracao_ms: int | None, agora: float | None = None) -> int:
    momento = time.time() if agora is None else agora
    with con:
        cursor = con.execute(
            "INSERT INTO eventos (momento, ouvido, skill, sucesso, duracao_ms) "
            "VALUES (?, ?, ?, ?, ?)",
            (momento, ouvido, skill, int(bool(sucesso)), duracao_ms),
        )
    return cursor.lastrowid


def recentes(con: sqlite3.Connection, limite: int = 10) -> list[sqlite3.Row]:
    consulta = "SELECT * FROM eventos ORDER BY momento DESC, id DESC LIMIT ?"
    return con.execute(consulta, (limite,)).fetchall()


def podar(con: sqlite3.Connection, retencao_dias: int, agora: float | None = None) -> int:
    """Apaga o que passou da retenção. Com 0 dias apaga tudo. Devolve quantos eventos saíram."""
    momento = time.time() if agora is None else agora
    with con:
        if retencao_dias <= 0:
            cursor = con.execute("DELETE FROM eventos")
        else:
            corte = momento - retencao_dias * SEGUNDOS_POR_DIA
            cursor = con.execute("DELETE FROM eventos WHERE momento < ?", (corte,))
    return cursor.rowcount


def erros(con: sqlite3.Connection, limite: int = 3) -> list[sqlite3.Row]:
    consulta = ("SELECT * FROM eventos WHERE sucesso = 0 "
                "ORDER BY momento DESC, id DESC LIMIT ?")
    return con.execute(consulta, (limite,)).fetchall()


def resumo_desde(con: sqlite3.Connection, inicio: float) -> tuple[int, int]:
    """(quantos comandos, quantos falharam) desde `inicio`."""
    linha = con.execute(
        "SELECT COUNT(*), COALESCE(SUM(sucesso = 0), 0) FROM eventos WHERE momento >= ?",
        (inicio,),
    ).fetchone()
    return linha[0], linha[1]


def desde(con: sqlite3.Connection, inicio: float, limite: int = 3) -> list[sqlite3.Row]:
    consulta = ("SELECT * FROM eventos WHERE momento >= ? "
                "ORDER BY momento DESC, id DESC LIMIT ?")
    return con.execute(consulta, (inicio, limite)).fetchall()