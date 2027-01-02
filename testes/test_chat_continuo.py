import unittest
from unittest.mock import Mock

from leonidas import historico

from leonidas.interface import reiniciar
from leonidas.interface.estado import Publicador


class TestChatContinuo(unittest.TestCase):
    def setUp(self):
        anterior = {"id": 7, "momento": 100.0, "origem": "voz", "pedido": "oi", "resposta": "Olá."}
        self.publicador = Publicador(guardar=lambda *_: 8, anteriores=[anterior])

    def test_comeca_com_as_conversas_anteriores_e_continua_a_numeracao(self):
        self.publicador.conversa(lambda _: "Feito.")("abra o zed")
        itens = self.publicador.historico()
        self.assertEqual([(i["id"], i["texto"], i["banco"]) for i in itens],
                         [(1, "oi", 7), (2, "abra o zed", 8)])

    def test_apagada_sai_do_balao(self):
        self.assertEqual(self.publicador.esquecer_uma(7), 1)
        self.assertEqual(self.publicador.historico(), [])
        self.assertIsNone(self.publicador.esquecer_uma(7))


class TestReiniciar(unittest.TestCase):
    def test_comando_fixo(self):
        rodar = Mock()
        self.assertTrue(reiniciar.pedir(rodar))
        self.assertEqual(rodar.call_args.args[0], reiniciar.COMANDO)

    def test_falha_vira_false(self):
        with self.assertLogs("leonidas.interface.reiniciar", "ERROR"):
            self.assertFalse(reiniciar.pedir(Mock(side_effect=OSError)))


class TestUltimasConversas(unittest.TestCase):
    def test_falha_no_banco_nao_impede_de_ligar(self):
        def quebrado():
            raise OSError("disco")

        hist = historico.Historico(abrir=quebrado)
        with self.assertLogs("leonidas.historico", "ERROR"):
            self.assertEqual(hist.ultimas_conversas(), [])
