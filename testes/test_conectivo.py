import unittest

from leonidas import perguntas
from leonidas.router import interpretar
from leonidas.texto import sem_conectivo


class TestConectivo(unittest.TestCase):
    def test_comando_com_e_no_comeco_e_reconhecido(self):
        for frase in ("E abra o Spotify", "Então, abra o Spotify", "E aí abra o Spotify"):
            self.assertEqual(interpretar(frase).skill, "abrir_app", frase)

    def test_comando_incompleto_pede_detalhe(self):
        self.assertEqual(perguntas.propor("E move isso aí."), perguntas.DETALHE)

    def test_e_com_acento_fica(self):
        self.assertEqual(sem_conectivo("É isso"), "É isso")

    def test_palavra_que_comeca_com_e_fica(self):
        self.assertEqual(sem_conectivo("Esvazie a lixeira"), "Esvazie a lixeira")


if __name__ == "__main__":
    unittest.main()
