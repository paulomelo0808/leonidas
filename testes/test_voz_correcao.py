import unittest

from leonidas.voz.correcao import corrigir_transcricao as c


class TestCorrecao(unittest.TestCase):
    def test_git(self):
        self.assertEqual(c("Geek status do Leonidas."), "Git status do Leonidas.")

    def test_git_escrito_em_duas_palavras(self):
        self.assertEqual(c("De each status do Leonidas."), "Git status do Leonidas.")

    def test_requirements(self):
        self.assertEqual(
            c("O que diz o requerimento do Leonidas?"),
            "O que diz o requirements do Leonidas?",
        )

    def test_leonidas_colado(self):
        self.assertEqual(c("Geach status duleonidas."), "Git status do Leonidas.")

    def test_loan_eaders(self):
        self.assertEqual(
            c("O que diz o requerimento do loan-eaders?"),
            "O que diz o requirements do Leonidas?",
        )

    def test_barra(self):
        self.assertEqual(
            c("Abra pasta Leonidas Baja Leonidas."),
            "Abra pasta Leonidas Barra Leonidas.",
        )

    def test_ambrapasta(self):
        self.assertEqual(
            c("Ambrapasta Leonidas Barra Leonidas."),
            "Abra pasta Leonidas Barra Leonidas.",
        )

    def test_avancar(self):
        self.assertEqual(c("Avonçar!"), "Avançar!")

    def test_texto_certo_nao_muda(self):
        self.assertEqual(c("Abra a pasta Downloads."), "Abra a pasta Downloads.")

    def test_nao_mexe_dentro_de_outra_palavra(self):
        self.assertEqual(c("geekdom"), "geekdom")


if __name__ == "__main__":
    unittest.main()
