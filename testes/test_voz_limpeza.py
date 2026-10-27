import unittest

from leonidas.voz.laco import executar_ciclo, limpar_para_fala
from leonidas.voz.limpeza import limpar_transcricao, sem_emoji


class TestLimparTranscricao(unittest.TestCase):
    def test_junta_a_gagueira(self):
        self.assertEqual(limpar_transcricao("Feche, feche, o Chrome."), "Feche o Chrome.")

    def test_tira_virgulas(self):
        self.assertEqual(limpar_transcricao("Abra, o Chrome."), "Abra o Chrome.")

    def test_descarta_fim(self):
        self.assertEqual(limpar_transcricao("FIM!"), "")

    def test_descarta_obrigado(self):
        self.assertEqual(limpar_transcricao("Obrigado."), "")

    def test_sim_fica_intacto(self):
        self.assertEqual(limpar_transcricao("Sim!"), "Sim!")


class TestEmoji(unittest.TestCase):
    def test_sem_emoji(self):
        self.assertEqual(sem_emoji("Ok 😊").strip(), "Ok")

    def test_fala_sem_emoji(self):
        self.assertEqual(limpar_para_fala("Tudo bem. 😊"), "Tudo bem.")


class TestCicloComAlucinacao(unittest.TestCase):
    def test_fim_nao_chega_ao_processar(self):
        chamadas = []
        continua = executar_ciclo(
            lambda: b"x", lambda p: "FIM!", chamadas.append, chamadas.append
        )
        self.assertTrue(continua)
        self.assertEqual(chamadas, [])


if __name__ == "__main__":
    unittest.main()
