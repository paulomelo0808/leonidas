import unittest

from leonidas.arquivos.falas import contagem_falada, tamanho_falado


class TestTamanhoFalado(unittest.TestCase):
    def test_valores(self):
        casos = {
            0: "0 bytes",
            1: "1 byte",
            999: "999 bytes",
            1000: "1 kilobyte",
            1500: "1,5 kilobytes",
            999_999: "1 megabyte",
            2_000_000: "2 megabytes",
            12_300_000: "12,3 megabytes",
            3_100_000_000: "3,1 gigabytes",
            2_500_000_000_000: "2,5 terabytes",
        }
        for total, esperado in casos.items():
            with self.subTest(total=total):
                self.assertEqual(tamanho_falado(total), esperado)


class TestContagemFalada(unittest.TestCase):
    def test_valores(self):
        casos = {
            (2, 1): "2 arquivos e 1 pasta",
            (1, 0): "1 arquivo",
            (0, 3): "3 pastas",
            (0, 0): "nada",
        }
        for (arquivos, pastas), esperado in casos.items():
            with self.subTest(arquivos=arquivos, pastas=pastas):
                self.assertEqual(contagem_falada(arquivos, pastas), esperado)