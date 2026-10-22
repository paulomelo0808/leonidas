import unittest
from unittest.mock import patch

from leonidas.despacho import processar
from leonidas.encerrar import Encerrar


class TestSair(unittest.TestCase):
    def test_comandos_de_saida(self):
        falas = ("sair", "Desliga o assistente!", "encerrar o leonidas", "fecha o Leo", "pare")
        for fala in falas:
            with self.subTest(fala=fala):
                with self.assertRaises(Encerrar):
                    processar(fala)

    def test_desligar_outra_coisa_nao_desliga_o_assistente(self):
        self.assertEqual(processar("desligar o computador"), "Não entendi.")


class TestErros(unittest.TestCase):
    def test_erro_inesperado_vira_mensagem(self):
        with patch("leonidas.registry.executar", side_effect=RuntimeError("x")):
            with self.assertLogs("leonidas.despacho", level="ERROR"):
                self.assertEqual(processar("repita oi"), "Algo deu errado.")


if __name__ == "__main__":
    unittest.main()