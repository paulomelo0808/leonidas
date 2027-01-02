import unittest
from unittest import mock

from leonidas.integracoes import clima
from leonidas.interface import painel

TEMPO = clima.Tempo(27.4, 28.0, 2, (clima.Dia(2, 31.0, 19.0, 10),))


class TestPainel(unittest.TestCase):
    def setUp(self):
        painel._guardado.update(ate=0.0, valor=None)
        self.addCleanup(painel._guardado.update, ate=0.0, valor=None)

    def test_clima_e_consultado_uma_vez_por_periodo(self):
        with mock.patch.object(clima, "buscar", return_value=TEMPO) as buscar:
            primeiro = painel._clima(lambda: 1000)
            self.assertEqual(painel._clima(lambda: 1100), primeiro)
            painel._clima(lambda: 1000 + painel.VALIDADE_CLIMA_S + 1)
        self.assertEqual((primeiro["temperatura"], primeiro["maxima"]), (27, 31))
        self.assertEqual(buscar.call_count, 2)

    def test_sem_rede_o_clima_fica_vazio(self):
        with mock.patch.object(clima, "buscar", side_effect=clima.ErroClima("x")):
            self.assertIsNone(painel._clima(lambda: 1000))

    def test_medidas_do_computador(self):
        pc = painel._computador()
        self.assertGreater(pc["ram_total"], 0)
        self.assertGreaterEqual(pc["ligado_s"], 0)
        self.assertGreater(pc["nucleos"], 0)
        self.assertLessEqual(len(pc["maiores"]), 3)


if __name__ == "__main__":
    unittest.main()
