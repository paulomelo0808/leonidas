import unittest

from leonidas.voz.transcrever import DICA_PADRAO, repete_a_dica


class TestEcoDaDica(unittest.TestCase):
    def test_eco_com_palavra_repetida(self):
        self.assertTrue(repete_a_dica("Abra, feche, maximize, restaure, restaure.", DICA_PADRAO))

    def test_eco_com_salto(self):
        self.assertTrue(repete_a_dica("Abra, feche, maximize, restaure, calculadora.", DICA_PADRAO))

    def test_trecho_continuo_continua_sendo_eco(self):
        self.assertTrue(repete_a_dica("Abra, feche, maximize", DICA_PADRAO))

    def test_duas_acoes_de_verdade_passam(self):
        self.assertFalse(repete_a_dica("Feche o Spotify e minimize a calculadora.", DICA_PADRAO))

    def test_outra_dupla_de_acoes_passa(self):
        self.assertFalse(repete_a_dica("Restaure o Zed e feche o Bruno.", DICA_PADRAO))

    def test_comando_simples_passa(self):
        self.assertFalse(repete_a_dica("Abra o Chrome.", DICA_PADRAO))

    def test_comando_curto_sem_artigo_passa(self):
        self.assertFalse(repete_a_dica("Abra Chrome.", DICA_PADRAO))

    def test_restaure_chrome_sem_artigo_passa(self):
        self.assertFalse(repete_a_dica("Restaure Chrome.", DICA_PADRAO))

    def test_sim_passa(self):
        self.assertFalse(repete_a_dica("Sim.", DICA_PADRAO))


if __name__ == "__main__":
    unittest.main()
