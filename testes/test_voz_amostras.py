import os
import tempfile
import unittest
import wave
from pathlib import Path

from leonidas.voz import amostras

PCM = bytes(3200)


class TestAmostras(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name) / "audios"

    def test_grava_wav_com_o_texto_no_nome(self):
        amostras.guardar(PCM, "O que é uma API?", self.pasta, 3)
        [arquivo] = self.pasta.glob("*.wav")
        self.assertIn("o-que-e-uma-api", arquivo.name)
        with wave.open(str(arquivo)) as audio:
            self.assertEqual((audio.getframerate(), audio.getnframes()), (16000, 1600))

    def test_apaga_o_que_passou_do_prazo(self):
        amostras.guardar(PCM, "antigo", self.pasta, 3)
        [velho] = self.pasta.glob("*.wav")
        os.utime(velho, (0, 0))
        amostras.guardar(PCM, "novo", self.pasta, 3)
        self.assertEqual([a.name.split("_")[-1] for a in self.pasta.glob("*.wav")], ["novo.wav"])

    def test_zero_dias_nao_grava(self):
        amostras.guardar(PCM, "nada", self.pasta, 0)
        self.assertFalse(self.pasta.exists())


if __name__ == "__main__":
    unittest.main()
