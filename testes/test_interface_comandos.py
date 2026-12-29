import unittest
from unittest import mock

from leonidas import registry
from leonidas.interface import comandos


class TestComandosDoSite(unittest.TestCase):
    def test_lista_so_tem_skills_que_existem_e_nao_sao_destrutivas(self):
        for nome in comandos.PERMITIDAS:
            with self.subTest(nome=nome):
                self.assertFalse(registry.obter(nome).destrutiva)

    def test_recusa_tudo_que_nao_e_consulta(self):
        for texto in ("sair", "desligar", "fecha o chrome", "abre a pasta downloads",
                      "sim", "diga oi", "o que é uma api", ""):
            with self.subTest(texto=texto):
                self.assertIsNone(comandos.preparar(texto))

    def test_aceita_abrir_programa(self):
        with mock.patch.object(registry, "executar", return_value="Abrindo Spotify.") as executar:
            comandos.preparar("abra o Spotify")("abra o Spotify")
        executar.assert_called_once_with("abrir_app", {"nome": "spotify"})

    def test_consulta_permitida_executa_a_skill(self):
        with mock.patch.object(registry, "executar", return_value="4 GB livres.") as executar:
            responder = comandos.preparar("mostre a memória")
            self.assertEqual(responder("mostre a memória"), "4 GB livres.")
        self.assertEqual(executar.call_args.args[0], "status")


if __name__ == "__main__":
    unittest.main()
