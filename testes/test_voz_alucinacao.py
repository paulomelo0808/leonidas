import unittest

from leonidas.voz.limpeza import limpar_transcricao


class TestAlucinacoesDeVideo(unittest.TestCase):
    def test_legendas_da_comunidade_amara(self):
        self.assertEqual(limpar_transcricao("Legendas pela comunidade de Amara.org"), "")

    def test_legendas_sem_o_de(self):
        self.assertEqual(limpar_transcricao("Legendas pela comunidade Amara.org"), "")

    def test_obrigado_por_assistir(self):
        self.assertEqual(limpar_transcricao("Obrigado por assistir!"), "")

    def test_inscreva_se_no_canal(self):
        self.assertEqual(limpar_transcricao("Inscreva-se no canal."), "")

    def test_comando_normal_fica(self):
        self.assertEqual(limpar_transcricao("Abra o Chrome."), "Abra o Chrome.")

    def test_comando_com_a_palavra_legendas_fica(self):
        self.assertEqual(limpar_transcricao("Abra as legendas."), "Abra as legendas.")


if __name__ == "__main__":
    unittest.main()
