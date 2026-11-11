import unittest

from leonidas.voz.limpeza import limpar_transcricao


class TestLimpezaComCorrecao(unittest.TestCase):
    def test_corrige_git(self):
        self.assertEqual(
            limpar_transcricao("Geek status do Leonidas."), "Git status do Leonidas."
        )

    def test_corrige_e_junta_repeticao(self):
        self.assertEqual(limpar_transcricao("Geek, geek status."), "Git status.")

    def test_corrige_barra(self):
        self.assertEqual(
            limpar_transcricao("Abra pasta Leonidas Baja Leonidas."),
            "Abra pasta Leonidas Barra Leonidas.",
        )

    def test_alucinacao_conexoes_com_br(self):
        self.assertEqual(limpar_transcricao("Conexões.com.br"), "")


if __name__ == "__main__":
    unittest.main()
