import unittest
from unittest import mock

from leonidas.voz import transcrever
from leonidas.voz.correcao import corrigir_transcricao as c


class _Segmento:
    def __init__(self, texto):
        self.text = texto


class _ModeloFalso:
    def __init__(self):
        self.chamadas = []

    def transcribe(self, audio, **kwargs):
        self.chamadas.append(kwargs)
        return [_Segmento("abra o chrome")], None


class TestVariantes(unittest.TestCase):
    def test_avanca(self):
        self.assertEqual(c("Avança!"), "Avançar!")



class TestModelo(unittest.TestCase):
    def test_modelo_padrao_e_medium(self):
        self.assertEqual(transcrever.MODELO, "medium")

    def test_envia_o_beam_ao_whisper(self):
        modelo = _ModeloFalso()
        t = transcrever.Transcritor(carregar=lambda nome: modelo)
        self.assertEqual(t.transcrever(b"\x01\x00" * 100), "abra o chrome")
        self.assertEqual(modelo.chamadas[0]["beam_size"], transcrever.BEAM_SIZE)
        self.assertEqual(modelo.chamadas[0]["language"], "pt")

    def test_carrega_com_as_threads_configuradas(self):
        with mock.patch("faster_whisper.WhisperModel") as whisper:
            transcrever._carregar_whisper("medium")
        whisper.assert_called_once_with(
            "medium", device="cpu", compute_type="int8", cpu_threads=transcrever.THREADS
        )


if __name__ == "__main__":
    unittest.main()
