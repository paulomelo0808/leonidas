import io
import unittest
from unittest import mock

from leonidas.integracoes.spotify import cliente


class _Resposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class EnviarTest(unittest.TestCase):
    def setUp(self):
        with mock.patch.object(cliente, "obter", return_value="id-falso"):
            self.spotify = cliente.SpotifyCliente()

    def enviar(self, corpo: bytes):
        with mock.patch.object(
            cliente.urllib.request, "urlopen", return_value=_Resposta(corpo)
        ):
            return self.spotify._enviar("POST", "https://x/y", None, "token")

    def test_corpo_json(self):
        self.assertEqual(self.enviar(b'{"a": 1}'), {"a": 1})

    def test_corpo_vazio(self):
        self.assertIsNone(self.enviar(b""))

    def test_corpo_que_nao_e_json_nao_e_erro(self):
        self.assertIsNone(self.enviar(b"OK"))


if __name__ == "__main__":
    unittest.main()