import unittest

from leonidas.confirmacao import Confirmacao, Gerente


class Relogio:
    def __init__(self):
        self.agora = 0.0

    def __call__(self) -> float:
        return self.agora


class TestGerente(unittest.TestCase):
    def setUp(self):
        self.relogio = Relogio()
        self.gerente = Gerente(validade=15.0, relogio=self.relogio)
        self.gerente.registrar(Confirmacao("Certeza?", lambda: "feito"))

    def test_sim_executa_a_acao(self):
        self.assertEqual(self.gerente.resolver("Sim, pode fechar."), "feito")

    def test_nao_cancela(self):
        self.assertEqual(self.gerente.resolver("Não."), "Cancelado.")

    def test_outro_texto_limpa_a_pendencia_e_vira_comando(self):
        self.assertIsNone(self.gerente.resolver("abre o zed"))
        self.assertIsNone(self.gerente.resolver("sim"))

    def test_pendencia_expira(self):
        self.relogio.agora = 16.0
        self.assertIsNone(self.gerente.resolver("sim"))

    def test_acao_roda_uma_vez_so(self):
        self.gerente.resolver("sim")
        self.assertIsNone(self.gerente.resolver("sim"))

    def test_sem_pendencia(self):
        self.assertIsNone(Gerente().resolver("sim"))


if __name__ == "__main__":
    unittest.main()