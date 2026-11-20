import sqlite3
import tempfile
import unittest
from pathlib import Path

from leonidas.banco import abrir, correcoes, eventos


class Base(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.con = abrir(Path(temporaria.name) / "leonidas.db")
        self.addCleanup(self.con.close)


class TestCorrecoes(Base):
    def test_contagem_sobe_a_cada_ocorrencia(self):
        self.assertEqual(correcoes.aprender(self.con, "abra e apace", "abra a pasta", 1.0), 1)
        self.assertEqual(correcoes.aprender(self.con, "abra e apace", "abra a pasta", 2.0), 2)

    def test_so_vale_depois_do_minimo(self):
        correcoes.aprender(self.con, "abra e apace", "abra a pasta")
        self.assertIsNone(correcoes.buscar(self.con, "abra e apace"))
        correcoes.aprender(self.con, "abra e apace", "abra a pasta")
        self.assertEqual(correcoes.buscar(self.con, "abra e apace"), "abra a pasta")

    def test_vence_o_par_mais_repetido_e_no_empate_o_mais_recente(self):
        for _ in range(3):
            correcoes.aprender(self.con, "x y", "certo a", 1.0)
        for _ in range(2):
            correcoes.aprender(self.con, "x y", "certo b", 5.0)
        self.assertEqual(correcoes.buscar(self.con, "x y"), "certo a")
        correcoes.aprender(self.con, "x y", "certo b", 9.0)  # empata em 3, e é o mais recente
        self.assertEqual(correcoes.buscar(self.con, "x y"), "certo b")

    def test_tabela_traz_so_o_que_vale(self):
        for _ in range(2):
            correcoes.aprender(self.con, "a b", "c d")
        correcoes.aprender(self.con, "e f", "g h")
        self.assertEqual(correcoes.tabela(self.con), {"a b": "c d"})
        self.assertEqual(correcoes.tabela(self.con, minimo_vezes=1), {"a b": "c d", "e f": "g h"})

    def test_esquecer(self):
        for _ in range(2):
            correcoes.aprender(self.con, "a b", "c d")
        self.assertEqual(correcoes.esquecer(self.con, "a b"), 1)
        self.assertIsNone(correcoes.buscar(self.con, "a b"))

    def test_par_igual_e_recusado(self):
        with self.assertRaises(sqlite3.IntegrityError):
            correcoes.aprender(self.con, "a b", "a b")


class TestConsultasDeEventos(Base):
    def test_erros_e_resumo(self):
        eventos.registrar(self.con, "ok1", "eco", True, 1, agora=100.0)
        eventos.registrar(self.con, "falhou1", "abrir_app", False, 1, agora=200.0)
        eventos.registrar(self.con, "falhou2", None, False, 1, agora=300.0)
        self.assertEqual([e["ouvido"] for e in eventos.erros(self.con, 5)], ["falhou2", "falhou1"])
        self.assertEqual(eventos.resumo_desde(self.con, 150.0), (2, 2))
        self.assertEqual(eventos.resumo_desde(self.con, 0.0), (3, 2))
        self.assertEqual(eventos.resumo_desde(self.con, 999.0), (0, 0))

    def test_desde_ordena_do_mais_novo(self):
        for i in range(4):
            eventos.registrar(self.con, f"c{i}", "eco", True, 1, agora=float(i))
        self.assertEqual([e["ouvido"] for e in eventos.desde(self.con, 1.0, 2)], ["c3", "c2"])

    def test_exemplo_guarda_a_frase_como_foi_dita(self):
        correcoes.aprender(self.con, "a b", "c d", 1.0, exemplo="C D!")
        correcoes.aprender(self.con, "a b", "c d", 2.0, exemplo="C d.")
        self.assertEqual(correcoes.buscar(self.con, "a b"), "C d.")