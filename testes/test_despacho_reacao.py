import unittest

from leonidas import despacho


class TestReacaoDoDespacho(unittest.TestCase):
    def test_nao_entendi_deixa_confuso_e_vale_uma_vez(self):
        despacho.processar("asdf qwer zxcv")
        self.assertEqual(despacho.retirar_reacao(), "confuso")
        self.assertIsNone(despacho.retirar_reacao())