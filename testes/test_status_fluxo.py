import unittest

from leonidas import registry
from leonidas.despacho import processar  # importa leonidas.skills e registra as skills


class TestStatusRegistrado(unittest.TestCase):
    def test_skills_de_status_estao_registradas(self):
        self.assertIsNotNone(registry.obter("status"))
        self.assertIsNotNone(registry.obter("app_aberto"))


class TestStatusFluxo(unittest.TestCase):
    def test_memoria(self):
        self.assertIn("memória", processar("quanto de memória estou usando?"))

    def test_cpu(self):
        self.assertIn("CPU", processar("como está a cpu?"))

    def test_internet_funcionando(self):
        self.assertIn("internet", processar("a internet está funcionando"))
