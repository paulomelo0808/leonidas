import logging
import sys
import unittest

from leonidas.logs import FormatadorJournal


def _registro(nivel, mensagem, exc_info=None):
    return logging.LogRecord("leonidas.teste", nivel, __file__, 1, mensagem, None, exc_info)


class TestFormatadorJournal(unittest.TestCase):
    def setUp(self):
        self.formatador = FormatadorJournal("%(name)s: %(message)s")

    def test_prioridade_por_nivel(self):
        esperado = {
            logging.CRITICAL: "<2>",
            logging.ERROR: "<3>",
            logging.WARNING: "<4>",
            logging.INFO: "<6>",
            logging.DEBUG: "<7>",
        }
        for nivel, prefixo in esperado.items():
            with self.subTest(nivel=nivel):
                texto = self.formatador.format(_registro(nivel, "oi"))
                self.assertEqual(texto, f"{prefixo}leonidas.teste: oi")

    def test_todas_as_linhas_do_traceback_levam_prefixo(self):
        try:
            raise ValueError("falhou")
        except ValueError:
            registro = _registro(logging.ERROR, "Algo deu errado", sys.exc_info())
        linhas = self.formatador.format(registro).splitlines()
        self.assertGreater(len(linhas), 1)
        self.assertTrue(all(linha.startswith("<3>") for linha in linhas))