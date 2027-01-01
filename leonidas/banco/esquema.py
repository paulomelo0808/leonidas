"""Esquema do banco: migrações aplicadas em ordem, controladas por PRAGMA user_version.

Para mudar o esquema NUNCA edite uma migração antiga: acrescente uma nova no fim da lista.
Tempos são segundos desde 1970 (time.time()).
"""
import sqlite3

MIGRACOES: list[tuple[str, ...]] = [
    (  # 1: o que o Leo ouviu e fez, e o contexto que sobrevive a reinícios
        """
        CREATE TABLE eventos (
            id INTEGER PRIMARY KEY,
            momento REAL NOT NULL,
            ouvido TEXT NOT NULL,
            skill TEXT,
            sucesso INTEGER NOT NULL CHECK (sucesso IN (0, 1)),
            duracao_ms INTEGER CHECK (duracao_ms IS NULL OR duracao_ms >= 0)
        )
        """,
        "CREATE INDEX eventos_momento ON eventos (momento)",
        "CREATE INDEX eventos_skill ON eventos (skill, sucesso)",
        """
        CREATE TABLE contexto (
            chave TEXT PRIMARY KEY,
            valor TEXT NOT NULL,
            atualizado_em REAL NOT NULL,
            expira_em REAL
        ) WITHOUT ROWID
        """,
        "CREATE INDEX contexto_expira ON contexto (expira_em)",
    ),
    (  # 2: correções aprendidas pelo reconhecimento de voz
        """
        CREATE TABLE correcoes (
            errado TEXT NOT NULL,
            certo TEXT NOT NULL,
            vezes INTEGER NOT NULL DEFAULT 1 CHECK (vezes >= 1),
            primeira_vez REAL NOT NULL,
            ultima_vez REAL NOT NULL,
            PRIMARY KEY (errado, certo),
            CHECK (errado <> certo)
        ) WITHOUT ROWID
        """,
        "CREATE INDEX correcoes_errado ON correcoes (errado)",
    ),
    (  # 3: a frase certa como foi dita (maiúsculas e acentos), para executá-la
        "ALTER TABLE correcoes ADD COLUMN exemplo TEXT NOT NULL DEFAULT ''",
    ),
    (  # 4: o que foi ditado (anotar, eco) não fica no banco: só um rótulo
        "UPDATE eventos SET ouvido = 'uma anotação' WHERE skill = 'anotar'",
        "UPDATE eventos SET ouvido = 'uma repetição' WHERE skill = 'eco'",
    ),
    (  # 5: perguntas livres e respostas
        """
        CREATE TABLE perguntas (
            id INTEGER PRIMARY KEY,
            momento REAL NOT NULL,
            pergunta TEXT NOT NULL,
            resposta TEXT NOT NULL
        )
        """,
    ),
    (  # 6: cada conversa (pedido e resposta), para consultar pela interface
        """
        CREATE TABLE conversas (
            id INTEGER PRIMARY KEY,
            momento REAL NOT NULL,
            origem TEXT NOT NULL CHECK (origem IN ('voz', 'web')),
            pedido TEXT NOT NULL,
            resposta TEXT NOT NULL,
            busca TEXT NOT NULL
        )
        """,
        "CREATE INDEX conversas_momento ON conversas (momento)",
    ),
]


class BancoMaisNovo(RuntimeError):
    """O arquivo foi criado por um Leo mais novo do que este código."""


def versao_do_esquema() -> int:
    return len(MIGRACOES)


def versao_do_banco(con: sqlite3.Connection) -> int:
    return con.execute("PRAGMA user_version").fetchone()[0]


def _aplicar(con: sqlite3.Connection, numero: int, comandos: tuple[str, ...]) -> None:
    con.execute("BEGIN IMMEDIATE")
    try:
        if versao_do_banco(con) >= numero:  # outro processo migrou enquanto esperávamos
            con.execute("ROLLBACK")
            return
        for comando in comandos:
            con.execute(comando)
        con.execute(f"PRAGMA user_version = {numero}")
        con.execute("COMMIT")
    except BaseException:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise


def migrar(con: sqlite3.Connection) -> int:
    """Leva o banco até a versão atual do esquema (conexão com isolation_level=None)."""
    alvo = len(MIGRACOES)
    atual = versao_do_banco(con)
    if atual > alvo:
        raise BancoMaisNovo(
            f"o banco está na versão {atual} e este Leo só conhece até a {alvo}; atualize o Leo"
        )
    for numero in range(atual + 1, alvo + 1):
        _aplicar(con, numero, MIGRACOES[numero - 1])
    return versao_do_banco(con)