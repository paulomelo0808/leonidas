import unittest
from datetime import datetime

from leonidas.dispositivo.repouso import Repouso, formatar_data, formatar_hora

AGORA = datetime(2026, 11, 25, 11, 35, 10)


class DisplayFalso:
    def __init__(self):
        self.enviados = []

    def repouso(self, data, hora, temp):
        self.enviados.append((data, hora, temp))


def criar(temperaturas, relogio):
    display = DisplayFalso()
    chamadas = []

    def temperatura():
        chamadas.append(1)
        return temperaturas.pop(0)

    repouso = Repouso(display, temperatura, agora=lambda: AGORA,
                      relogio=lambda: relogio[0])
    return repouso, display, chamadas


class TestFormatos(unittest.TestCase):
    def test_data_e_hora(self):
        self.assertEqual(formatar_data(AGORA), "qua 25/11")
        self.assertEqual(formatar_hora(AGORA), "11:35")

    def test_zeros_a_esquerda(self):
        dia = datetime(2026, 3, 2, 7, 5)
        self.assertEqual(formatar_data(dia), "seg 02/03")
        self.assertEqual(formatar_hora(dia), "07:05")


class TestRepouso(unittest.TestCase):
    def test_envia_data_hora_e_temperatura(self):
        repouso, display, _ = criar([23], [1000.0])
        repouso.atualizar()
        self.assertEqual(display.enviados, [("qua 25/11", "11:35", "23")])

    def test_temperatura_fica_em_cache_por_dez_minutos(self):
        relogio = [1000.0]
        repouso, display, chamadas = criar([23, 24], relogio)
        repouso.atualizar()
        relogio[0] = 1500.0
        repouso.atualizar()
        self.assertEqual(len(chamadas), 1)
        self.assertEqual(display.enviados[-1][2], "23")
        relogio[0] = 1601.0
        repouso.atualizar()
        self.assertEqual(len(chamadas), 2)
        self.assertEqual(display.enviados[-1][2], "24")

    def test_falha_na_rede_tenta_de_novo_em_um_minuto(self):
        relogio = [1000.0]
        repouso, display, chamadas = criar([None, 20], relogio)
        repouso.atualizar()
        self.assertEqual(display.enviados[-1][2], "")
        relogio[0] = 1030.0
        repouso.atualizar()
        self.assertEqual(len(chamadas), 1)
        relogio[0] = 1061.0
        repouso.atualizar()
        self.assertEqual(display.enviados[-1][2], "20")

    def test_mantem_a_ultima_temperatura_se_a_rede_cair(self):
        relogio = [1000.0]
        repouso, display, _ = criar([23, None], relogio)
        repouso.atualizar()
        relogio[0] = 1601.0
        repouso.atualizar()
        self.assertEqual(display.enviados[-1][2], "23")


if __name__ == "__main__":
    unittest.main()