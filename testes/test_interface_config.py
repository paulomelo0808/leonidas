import os
import tempfile
import unittest
from unittest import mock

from leonidas import perguntas
from leonidas.configuracao import leitor
from leonidas.interface import config_site


class TestConfigDoSite(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        ambiente = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": pasta.name})
        ambiente.start()
        leitor.recarregar()
        self.addCleanup(leitor.atual.cache_clear)
        self.addCleanup(ambiente.stop)

    def test_grava_restaura_e_respeita_limites(self):
        self.assertEqual(config_site.ajustar("fala.velocidade", 1.2), "Salvo.")
        self.assertEqual(leitor.atual().valor("fala.velocidade"), 1.2)
        self.assertEqual(config_site.ajustar("fala.velocidade", 9), "Valor não aceito.")
        config_site.ajustar("fala.velocidade", None)
        self.assertEqual(leitor.atual().valor("fala.velocidade"), 1.08)

    def test_o_que_nao_esta_na_lista_nao_muda(self):
        for chave in ("interface.porta", "clima.latitude", "x.y", None):
            self.assertNotEqual(config_site.ajustar(chave, 1), "Salvo.")
        with self.assertLogs("leonidas.interface.config_site", "WARNING"):
            self.assertNotEqual(config_site.ajustar("seguranca.retencao_dias", 0), "Salvo.")

    def test_modelo_precisa_estar_instalado(self):
        with mock.patch.object(config_site, "_modelos", return_value=["a:1"]):
            self.assertNotEqual(config_site.escolher_modelo("b"), "Salvo.")
            self.assertEqual(config_site.escolher_modelo("a:1"), "Salvo.")
        self.assertEqual(perguntas.modelo(), "a:1")

    def test_cidade_vira_coordenadas(self):
        achado = {"results": [{"name": "Salinas", "admin1": "Minas Gerais",
                               "latitude": -16.17, "longitude": -42.29}]}
        with mock.patch.object(config_site, "_json", return_value=achado):
            self.assertIn("Salinas", config_site.escolher_cidade("salinas"))
        self.assertEqual(leitor.atual().valor("clima.latitude"), -16.17)

    def test_sem_perguntar_vai_direto(self):
        config_site.ajustar("conversa.perguntar", 0)
        with mock.patch.object(perguntas, "responder", return_value="r"):
            self.assertEqual(perguntas.propor("o que é uma api"), "r")


if __name__ == "__main__":
    unittest.main()
