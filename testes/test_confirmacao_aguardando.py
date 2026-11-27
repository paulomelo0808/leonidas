import unittest

from leonidas import despacho
from leonidas.confirmacao import Confirmacao, Gerente, Pergunta


class Relogio:
    def __init__(self):
        self.agora = 0.0

    def __call__(self):
        return self.agora


class GerenteAguardandoTest(unittest.TestCase):
    def test_sem_pendencia(self):
        self.assertFalse(Gerente().aguardando())

    def test_confirmacao_pendente_ate_ser_respondida(self):
        gerente = Gerente()
        gerente.registrar(Confirmacao("Fechar?", lambda: "Fechado."))
        self.assertTrue(gerente.aguardando())
        gerente.resolver("sim")
        self.assertFalse(gerente.aguardando())

    def test_pergunta_aberta_pendente(self):
        gerente = Gerente()
        gerente.registrar(Pergunta("De qual projeto?", lambda t: t))
        self.assertTrue(gerente.aguardando())
        gerente.resolver("biovox")
        self.assertFalse(gerente.aguardando())

    def test_pendencia_expira(self):
        relogio = Relogio()
        gerente = Gerente(validade=15.0, relogio=relogio)
        gerente.registrar(Confirmacao("Fechar?", lambda: "Fechado."))
        relogio.agora = 16.0
        self.assertFalse(gerente.aguardando())

    def test_cancelar_encerra_a_espera(self):
        gerente = Gerente()
        gerente.registrar(Confirmacao("Fechar?", lambda: "Fechado."))
        gerente.resolver("nao")
        self.assertFalse(gerente.aguardando())


class DespachoAguardandoTest(unittest.TestCase):
    def test_aguardando_resposta_segue_o_gerente(self):
        self.addCleanup(despacho._gerente.resolver, "nao")
        self.assertFalse(despacho.aguardando_resposta())
        despacho._gerente.registrar(Confirmacao("Fechar?", lambda: "Fechado."))
        self.assertTrue(despacho.aguardando_resposta())


if __name__ == "__main__":
    unittest.main()