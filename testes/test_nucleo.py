import unittest

from leonidas import registry
from leonidas.despacho import processar
from leonidas.router import interpretar
from leonidas.texto import normalizar


class TestTexto(unittest.TestCase):
    def test_normaliza_acento_e_pontuacao(self):
        self.assertEqual(normalizar("  Léo, ABRA o Zed! "), "leo abra o zed")


class TestRegistry(unittest.TestCase):
    def test_skill_duplicada_falha(self):
        with self.assertRaises(ValueError):
            registry.skill("eco")(lambda: "")

    def test_parametros_errados_falham(self):
        with self.assertRaises(ValueError):
            registry.executar("eco", {"outro": "x"})

    def test_skill_inexistente_falha(self):
        with self.assertRaises(KeyError):
            registry.executar("nao_existe", {})


class TestRouter(unittest.TestCase):
    def test_reconhece_regra(self):
        intencao = interpretar("Repita olá mundo")
        self.assertEqual(intencao.skill, "eco")
        self.assertEqual(intencao.argumentos, {"texto": "ola mundo"})

    def test_texto_desconhecido(self):
        self.assertIsNone(interpretar("blá blá"))


class TestDespacho(unittest.TestCase):
    def test_fluxo_completo(self):
        self.assertEqual(processar("repita teste"), "teste")

    def test_nao_entendi(self):
        self.assertEqual(processar("xyz"), "Não entendi.")


if __name__ == "__main__":
    unittest.main()