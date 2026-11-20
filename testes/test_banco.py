import sqlite3
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas.banco import (BancoMaisNovo, abrir, caminho_padrao, esquema,
                            versao_do_banco, versao_do_esquema, correcoes)

INSERIR_EVENTO = ("INSERT INTO eventos (momento, ouvido, skill, sucesso, duracao_ms) "
                  "VALUES (?, ?, ?, ?, ?)")
GRAVAR_CONTEXTO = (
    "INSERT INTO contexto (chave, valor, atualizado_em, expira_em) VALUES (?, ?, ?, ?) "
    "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor, "
    "atualizado_em = excluded.atualizado_em, expira_em = excluded.expira_em"
)


class BaseBanco(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.arquivo = Path(temporaria.name) / "dados" / "leonidas.db"

    def abrir(self):
        con = abrir(self.arquivo)
        self.addCleanup(con.close)
        return con

    def tabelas(self, con):
        consulta = "SELECT name FROM sqlite_master WHERE type = 'table'"
        return {linha["name"] for linha in con.execute(consulta)}


class TestCriacao(BaseBanco):
    def test_cria_arquivo_tabelas_e_versao(self):
        con = self.abrir()
        self.assertTrue(self.arquivo.is_file())
        self.assertLessEqual({"eventos", "contexto"}, self.tabelas(con))
        self.assertEqual(versao_do_banco(con), versao_do_esquema())

    def test_arquivo_so_do_dono(self):
        self.abrir()
        self.assertEqual(stat.S_IMODE(self.arquivo.stat().st_mode), 0o600)

    def test_caminho_padrao(self):
        with patch.object(Path, "home", return_value=Path("/casa")):
            self.assertEqual(caminho_padrao(),
                             Path("/casa/.local/share/leonidas/leonidas.db"))

    def test_sem_caminho_usa_o_padrao(self):
        with patch("leonidas.banco.conexao.caminho_padrao", return_value=self.arquivo):
            con = abrir()
        self.addCleanup(con.close)
        self.assertTrue(self.arquivo.is_file())

    def test_wal_e_chaves_estrangeiras(self):
        con = self.abrir()
        self.assertEqual(con.execute("PRAGMA journal_mode").fetchone()[0], "wal")
        self.assertEqual(con.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_reabrir_mantem_os_dados(self):
        con = self.abrir()
        with con:
            con.execute(INSERIR_EVENTO, (1.0, "abre o chrome", "abrir_app", 1, 120))
        con.close()
        outra = self.abrir()
        self.assertEqual(outra.execute("SELECT COUNT(*) FROM eventos").fetchone()[0], 1)

    def test_transacao_normal_depois_de_abrir(self):
        con = self.abrir()
        con.execute(INSERIR_EVENTO, (1.0, "oi", None, 1, None))
        con.rollback()
        self.assertEqual(con.execute("SELECT COUNT(*) FROM eventos").fetchone()[0], 0)


class TestEventos(BaseBanco):
    def test_evento_sem_skill_e_sem_duracao(self):
        con = self.abrir()
        with con:
            con.execute(INSERIR_EVENTO, (1.0, "fala mais devagar", None, 0, None))
        linha = con.execute("SELECT * FROM eventos").fetchone()
        self.assertIsNone(linha["skill"])
        self.assertEqual(linha["sucesso"], 0)

    def test_recusa_sucesso_invalido(self):
        con = self.abrir()
        with self.assertRaises(sqlite3.IntegrityError):
            con.execute(INSERIR_EVENTO, (1.0, "oi", "eco", 2, 10))

    def test_recusa_duracao_negativa(self):
        con = self.abrir()
        with self.assertRaises(sqlite3.IntegrityError):
            con.execute(INSERIR_EVENTO, (1.0, "oi", "eco", 1, -1))

    def test_recusa_ouvido_vazio(self):
        con = self.abrir()
        with self.assertRaises(sqlite3.IntegrityError):
            con.execute(INSERIR_EVENTO, (1.0, None, "eco", 1, 10))


class TestContexto(BaseBanco):
    def test_gravar_de_novo_atualiza(self):
        con = self.abrir()
        with con:
            con.execute(GRAVAR_CONTEXTO, ("pasta_atual", "/home/a", 1.0, None))
            con.execute(GRAVAR_CONTEXTO, ("pasta_atual", "/home/b", 2.0, None))
        linhas = con.execute("SELECT * FROM contexto").fetchall()
        self.assertEqual(len(linhas), 1)
        self.assertEqual(linhas[0]["valor"], "/home/b")

    def test_chave_duplicada_sem_upsert_falha(self):
        con = self.abrir()
        con.execute("INSERT INTO contexto VALUES ('k', 'v', 1.0, NULL)")
        with self.assertRaises(sqlite3.IntegrityError):
            con.execute("INSERT INTO contexto VALUES ('k', 'w', 2.0, NULL)")

    def test_validade_filtra_o_que_expirou(self):
        con = self.abrir()
        with con:
            con.execute(GRAVAR_CONTEXTO, ("sem_validade", "a", 1.0, None))
            con.execute(GRAVAR_CONTEXTO, ("valida", "b", 1.0, 200.0))
            con.execute(GRAVAR_CONTEXTO, ("vencida", "c", 1.0, 50.0))
        consulta = "SELECT chave FROM contexto WHERE expira_em IS NULL OR expira_em > ?"
        vivas = {linha["chave"] for linha in con.execute(consulta, (100.0,))}
        self.assertEqual(vivas, {"sem_validade", "valida"})


class TestMigracao(BaseBanco):
    def test_migrar_de_novo_nao_muda_nada(self):
        con = self.abrir()
        self.assertEqual(esquema.migrar(con), versao_do_esquema())

    def test_recusa_banco_mais_novo(self):
        self.arquivo.parent.mkdir(parents=True)
        bruto = sqlite3.connect(self.arquivo)
        bruto.execute(f"PRAGMA user_version = {versao_do_esquema() + 1}")
        bruto.close()
        with self.assertRaises(BancoMaisNovo):
            abrir(self.arquivo)

    def test_migracao_que_falha_nao_deixa_nada_pela_metade(self):
        quebrada = [("CREATE TABLE a (x)", "CREATE TABLE a (x)")]  # a segunda falha
        with patch.object(esquema, "MIGRACOES", quebrada):
            with self.assertRaises(sqlite3.OperationalError):
                abrir(self.arquivo)
        bruto = sqlite3.connect(self.arquivo)
        self.addCleanup(bruto.close)
        self.assertEqual(bruto.execute("PRAGMA user_version").fetchone()[0], 0)
        self.assertEqual(bruto.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0], 0)

    def test_atualizacao_para_uma_versao_nova_preserva_os_dados(self):
        primeira = ("CREATE TABLE a (x)",)
        segunda = ("CREATE TABLE b (y)",)
        with patch.object(esquema, "MIGRACOES", [primeira]):
            con = abrir(self.arquivo)
            with con:
                con.execute("INSERT INTO a VALUES (1)")
            con.close()
        with patch.object(esquema, "MIGRACOES", [primeira, segunda]):
            con = abrir(self.arquivo)
            self.addCleanup(con.close)
            self.assertEqual(versao_do_banco(con), 2)
            self.assertLessEqual({"a", "b"}, self.tabelas(con))
            self.assertEqual(con.execute("SELECT x FROM a").fetchone()[0], 1)

    def test_correcoes_da_versao_2_continuam_valendo_na_3(self):
        with patch.object(esquema, "MIGRACOES", esquema.MIGRACOES[:2]):
            antigo = abrir(self.arquivo)
            antigo.execute("INSERT INTO correcoes (errado, certo, vezes, primeira_vez, ultima_vez) "
                           "VALUES ('a b', 'c d', 2, 1.0, 1.0)")
            antigo.commit()
            antigo.close()
        con = self.abrir()
        self.assertEqual(versao_do_banco(con), versao_do_esquema())
        self.assertEqual(correcoes.buscar(con, "a b"), "c d")


    def test_migracao_4_limpa_o_que_foi_ditado(self):
        with patch.object(esquema, "MIGRACOES", esquema.MIGRACOES[:3]):
            antigo = abrir(self.arquivo)
            for ouvido, skill in [("anota que a senha é 1234", "anotar"),
                                  ("repita oi", "eco"), ("abre o chrome", "abrir_app")]:
                antigo.execute("INSERT INTO eventos (momento, ouvido, skill, sucesso) "
                               "VALUES (1.0, ?, ?, 1)", (ouvido, skill))
            antigo.commit()
            antigo.close()
        con = self.abrir()
        textos = {r["skill"]: r["ouvido"] for r in con.execute("SELECT skill, ouvido FROM eventos")}
        self.assertEqual(textos, {"anotar": "uma anotação", "eco": "uma repetição",
                                  "abrir_app": "abre o chrome"})  