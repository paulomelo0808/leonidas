"""Perguntas feitas ao Leo e as respostas, para consultar depois."""
import time

from leonidas.banco import conexao


def guardar(pergunta: str, resposta: str, caminho=None) -> None:
    con = conexao.abrir(caminho)  # uma conexão por chamada: vale em qualquer fio
    try:
        with con:
            con.execute(
                "INSERT INTO perguntas (momento, pergunta, resposta) VALUES (?, ?, ?)",
                (time.time(), pergunta.strip(), resposta))
    finally:
        con.close()
