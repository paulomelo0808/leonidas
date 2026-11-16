import unittest

from leonidas.voz.correcao import corrigir_transcricao


class TestApasta(unittest.TestCase):
    def test_apasta_vira_a_pasta(self):
        self.assertEqual(
            corrigir_transcricao("Compacte apasta pacote teste"),
            "Compacte a pasta pacote teste",
        )
        self.assertEqual(
            corrigir_transcricao("Abra apasta leo teste."), "Abra a pasta leo teste."
        )

    def test_so_palavra_inteira(self):
        self.assertEqual(corrigir_transcricao("A pasta apastada"), "A pasta apastada")
