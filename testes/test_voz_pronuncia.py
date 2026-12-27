import unittest

from leonidas.voz.laco import limpar_para_fala
from leonidas.voz.pronuncia import preparar_pronuncia as p


class TestUnidades(unittest.TestCase):
    def test_plural(self):
        self.assertEqual(p("104 GB livres"), "104 gigabytes livres")

    def test_singular(self):
        self.assertEqual(p("1 GB"), "1 gigabyte")

    def test_decimal(self):
        self.assertEqual(p("7,2 GB"), "7,2 gigabytes")

    def test_hertz(self):
        self.assertEqual(p("3,6 GHz"), "3,6 gigahertz")

    def test_sem_numero_nao_muda(self):
        self.assertEqual(p("em GB"), "em GB")


class TestRam(unittest.TestCase):
    def test_ram_vira_palavra(self):
        self.assertEqual(p("A RAM está boa."), "A ram está boa.")

    def test_nao_mexe_em_outra_palavra(self):
        self.assertEqual(p("RAMO"), "RAMO")


class TestNomes(unittest.TestCase):
    def test_python(self):
        self.assertEqual(p("Python 3.13"), "pai ton 3.13")

    def test_llama(self):
        self.assertEqual(p("Llama Server"), "lhama Server")

    def test_nao_mexe_dentro_de_outra_palavra(self):
        self.assertEqual(p("pythonic"), "pythonic")

    def test_underscore_entre_palavras(self):
        self.assertEqual(p("janela_arquivos"), "janela arquivos")


class TestNoLaco(unittest.TestCase):
    def test_underscore_nao_some_mais(self):
        self.assertEqual(
            limpar_para_fala("O arquivo janela_arquivos"), "O arquivo janela arquivos."
        )

    def test_italico_com_underscore_continua_limpo(self):
        self.assertEqual(limpar_para_fala("isso é _importante_"), "isso é importante.")

    def test_unidade_e_ram_no_texto_falado(self):
        self.assertEqual(
            limpar_para_fala("A RAM tem 104 GB livres."),
            "A ram tem 104 gigabytes livres.",
        )


if __name__ == "__main__":
    unittest.main()
