import unittest

from leonidas.voz.limpeza import limpar_transcricao


class TestSoPontuacao(unittest.TestCase):
    def test_sem_letra_nem_numero_vira_vazio(self):
        for texto in ("", ".", "...", "!", " ? ", ", ."):
            with self.subTest(texto=texto):
                self.assertEqual(limpar_transcricao(texto), "")

    def test_texto_com_palavra_continua(self):
        self.assertEqual(limpar_transcricao("Sim."), "Sim.")


if __name__ == "__main__":
    unittest.main()
