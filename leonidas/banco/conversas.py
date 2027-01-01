"""Conversas com o Leo: o que foi pedido e o que ele respondeu."""
import sqlite3
import time

from leonidas.banco import conexao
from leonidas.texto import normalizar

SEGUNDOS_POR_DIA = 86400
MESMO_TURNO_S = 5.0  # o comando e a pergunta são gravados junto com a conversa
PAGINA_MAXIMA = 50


def guardar(con: sqlite3.Connection, origem: str, pedido: str, resposta: str,
            agora: float | None = None) -> int:
    momento = time.time() if agora is None else agora
    # Texto sem acentos e maiúsculas, para a busca achar "memoria" em "Memória".
    busca = f"{normalizar(pedido)}\n{normalizar(resposta)}"
    with con:
        cursor = con.execute(
            "INSERT INTO conversas (momento, origem, pedido, resposta, busca) "
            "VALUES (?, ?, ?, ?, ?)",
            (momento, origem, pedido.strip(), resposta, busca),
        )
    return cursor.lastrowid


def listar(con: sqlite3.Connection, termo: str = "", antes_de: int | None = None,
           limite: int = 20) -> list[sqlite3.Row]:
    """Da mais nova para a mais antiga. `antes_de` é o último id da página anterior."""
    procurado = normalizar(termo)
    if termo.strip() and not procurado:
        return []  # só pontuação: não vale como "sem filtro"
    consulta = ("SELECT id, momento, origem, pedido, resposta FROM conversas "
                "WHERE (? = '' OR instr(busca, ?) > 0) AND (? IS NULL OR id < ?) "
                "ORDER BY id DESC LIMIT ?")
    limite = max(1, min(limite, PAGINA_MAXIMA))
    return con.execute(consulta, (procurado, procurado, antes_de, antes_de, limite)).fetchall()


def apagar(con: sqlite3.Connection, numero: int) -> bool:
    with con:
        linha = con.execute(
            "SELECT momento, pedido, resposta FROM conversas WHERE id = ?", (numero,)).fetchone()
        if linha is None:
            return False
        momento, pedido, resposta = linha
        con.execute("DELETE FROM conversas WHERE id = ?", (numero,))
        # A mesma fala também fica no registro de comandos e no de perguntas.
        con.execute("DELETE FROM eventos WHERE ouvido = ? AND abs(momento - ?) <= ?",
                    (pedido, momento, MESMO_TURNO_S))
        con.execute("DELETE FROM perguntas WHERE resposta = ? AND abs(momento - ?) <= ?",
                    (resposta, momento, MESMO_TURNO_S))
    return True


def podar(con: sqlite3.Connection, retencao_dias: int, agora: float | None = None) -> int:
    """Apaga o que passou da retenção. Com 0 dias apaga tudo."""
    momento = time.time() if agora is None else agora
    with con:
        if retencao_dias <= 0:
            cursor = con.execute("DELETE FROM conversas")
        else:
            corte = momento - retencao_dias * SEGUNDOS_POR_DIA
            cursor = con.execute("DELETE FROM conversas WHERE momento < ?", (corte,))
    return cursor.rowcount


def pagina(termo: str = "", antes_de: int | None = None, limite: int = 20,
           caminho=None) -> dict:
    """Uma página para a interface: os itens e se ainda há conversas mais antigas."""
    con = conexao.abrir(caminho)  # uma conexão por pedido: vale em qualquer fio
    try:
        # Pede uma a mais só para saber se existe próxima página.
        limite = max(1, min(limite, PAGINA_MAXIMA - 1))
        linhas = listar(con, termo, antes_de, limite + 1)
    finally:
        con.close()
    return {"itens": [dict(linha) for linha in linhas[:limite]],
            "mais": len(linhas) > limite}


def apagar_uma(numero: int, caminho=None) -> bool:
    con = conexao.abrir(caminho)
    try:
        return apagar(con, numero)
    finally:
        con.close()
