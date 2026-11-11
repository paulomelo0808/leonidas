import unittest

from leonidas.voz.correcao import corrigir_transcricao as c
from leonidas.voz.transcrever import repete_a_dica

DICA = "Abra, feche, restaure, pasta: Chrome, Spotify, Zed, Conexões, Calculadora."


class TestVariantesNovas(unittest.TestCase):
    def test_avonca(self):
        self.assertEqual(c("Avonça!"), "Avançar!")

    def test_homey(self):
        self.assertEqual(c("Abra pasta homey."), "Abra pasta home.")


class TestEcoSoDeNomes(unittest.TestCase):
    def test_conexoes_calculadora_e_eco(self):
        self.assertTrue(repete_a_dica("Conexões Calculadora.", DICA))

    def test_dois_nomes_quaisquer_sao_eco(self):
        self.assertTrue(repete_a_dica("Chrome Spotify", DICA))

    def test_verbo_com_nome_nao_e_eco(self):
        self.assertFalse(repete_a_dica("Abra Chrome", DICA))

    def test_restaure_chrome_nao_e_eco(self):
        self.assertFalse(repete_a_dica("Restaure Chrome", DICA))

    def test_um_nome_so_nao_e_eco(self):
        self.assertFalse(repete_a_dica("Calculadora.", DICA))

    def test_palavra_fora_da_dica_nao_e_eco(self):
        self.assertFalse(repete_a_dica("Chrome banana", DICA))


if __name__ == "__main__":
    unittest.main()
