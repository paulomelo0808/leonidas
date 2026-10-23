import unittest

from leonidas.router import interpretar


class TestStatusRegra(unittest.TestCase):
    def test_frases_que_devem_ser_status(self):
        for frase in (
            "quanto de memória estou usando?",
            "como está a cpu?",
            "qual é o meu ip",
            "quanto espaço tenho no disco",
        ):
            with self.subTest(frase=frase):
                intencao = interpretar(frase)
                self.assertIsNotNone(intencao)
                self.assertEqual(intencao.skill, "status")

    def test_frases_que_nao_devem_ser_status(self):
        for frase in (
            "qual a temperatura da cpu?",
            "qual a melhor memória para comprar?",
            "como faço para liberar espaço no disco?",
            "qual a velocidade da minha internet?",
        ):
            with self.subTest(frase=frase):
                intencao = interpretar(frase)
                self.assertTrue(intencao is None or intencao.skill != "status")
