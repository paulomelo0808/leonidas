import unittest

from leonidas.reacao import escolher


class TestReacao(unittest.TestCase):
    def test_nao_entendi_deixa_confuso(self):
        self.assertEqual(escolher(None, "Não entendi.", False), "confuso")

    def test_nao_entendi_do_gerente_tambem(self):
        self.assertEqual(
            escolher(None, "Não entendi. Diga sim ou não.", False), "confuso"
        )

    def test_acao_concluida_deixa_feliz(self):
        self.assertEqual(escolher("fechar", "Fechando Zed.", True), "feliz")

    def test_acao_que_falhou_nao_faz_nada(self):
        self.assertIsNone(escolher("fechar", "Não achei o Zed.", False))

    def test_consulta_nao_faz_nada(self):
        self.assertIsNone(escolher("status", "5 gigas.", True))