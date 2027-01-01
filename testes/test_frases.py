import unittest

from leonidas.frases import MODELOS, Variador

PERGUNTA = "Mover nota.txt, da pasta Origem, para Destino? Diga sim ou não."


class TestVariador(unittest.TestCase):
    def test_mantem_o_que_foi_entendido_e_pede_sim_ou_nao(self):
        for modelo in MODELOS:
            frase = Variador(lambda _opcoes, m=modelo: m).variar(PERGUNTA)
            self.assertIn("over nota.txt, da pasta Origem, para Destino", frase)
            self.assertIn("im ou não", frase)

    def test_nao_repete_a_ultima(self):
        variador = Variador()
        anterior = None
        for _ in range(30):
            frase = variador.variar(PERGUNTA)
            self.assertNotEqual(frase, anterior)
            anterior = frase

    def test_outras_frases_ficam_iguais(self):
        outra = "Esvaziar a lixeira? Diga sim ou não."
        self.assertEqual(Variador().variar(outra), outra)


if __name__ == "__main__":
    unittest.main()
