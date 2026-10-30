import unittest

from leonidas.voz.laco import AVISO_CORTE, LIMITE_FALA, limitar_para_fala, limpar_para_fala


class TestLimitarParaFala(unittest.TestCase):
    def test_texto_curto_fica_igual(self):
        self.assertEqual(limitar_para_fala("Abrindo Spotify.", 50), "Abrindo Spotify.")

    def test_corta_em_fim_de_frase_e_avisa(self):
        texto = "Primeira frase. Segunda frase. Terceira frase longa demais."
        self.assertEqual(
            limitar_para_fala(texto, 35), f"Primeira frase. Segunda frase. {AVISO_CORTE}"
        )

    def test_primeira_frase_longa_corta_na_palavra(self):
        texto = "palavra " * 10 + "fim."
        self.assertEqual(limitar_para_fala(texto, 20), f"palavra palavra. {AVISO_CORTE}")

    def test_decimal_nao_quebra_a_frase(self):
        texto = "A versão 3.5 saiu hoje. Outra frase qualquer."
        self.assertEqual(
            limitar_para_fala(texto, 30), f"A versão 3.5 saiu hoje. {AVISO_CORTE}"
        )

    def test_limpar_para_fala_aplica_o_limite(self):
        falado = limpar_para_fala("Frase número um. " * 40)
        self.assertTrue(falado.endswith(AVISO_CORTE))
        self.assertLessEqual(len(falado), LIMITE_FALA + len(AVISO_CORTE) + 1)