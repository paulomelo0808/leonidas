import unittest
from unittest import mock

from leonidas.integracoes.spotify import mpris


def saida(texto):
    return mock.patch.object(mpris, "_gdbus", return_value=texto)


class MprisTest(unittest.TestCase):
    def test_estado(self):
        for texto, esperado in (
            ("(<'Playing'>,)\n", "Playing"),
            ("(<'Paused'>,)\n", "Paused"),
            ("(<'Stopped'>,)\n", "Stopped"),
            (None, None),
            ("lixo", None),
        ):
            with saida(texto):
                self.assertEqual(mpris.estado(), esperado, texto)

    def test_esta_tocando(self):
        with saida("(<'Playing'>,)"):
            self.assertTrue(mpris.esta_tocando())
        with saida("(<'Paused'>,)"):
            self.assertFalse(mpris.esta_tocando())
        with saida(None):
            self.assertFalse(mpris.esta_tocando())

    def test_posicao_em_segundos(self):
        with saida("(<int64 4500000>,)\n"):
            self.assertEqual(mpris.posicao_s(), 4.5)
        with saida(None):
            self.assertIsNone(mpris.posicao_s())

    def test_comandos_dependem_do_gdbus(self):
        with saida(""):
            self.assertTrue(mpris.pausar())
            self.assertTrue(mpris.retomar())
            self.assertTrue(mpris.proxima())
            self.assertTrue(mpris.anterior())
        with saida(None):
            self.assertFalse(mpris.pausar())
            self.assertFalse(mpris.proxima())

    def test_sem_gdbus_nao_levanta_erro(self):
        with mock.patch.object(mpris.subprocess, "run", side_effect=FileNotFoundError):
            self.assertIsNone(mpris.estado())
            self.assertFalse(mpris.retomar())


if __name__ == "__main__":
    unittest.main()