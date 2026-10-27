import unittest

import numpy as np

from leonidas.voz.acordar import AMOSTRAS_BLOCO, aguardar_ativacao, esvaziar

BLOCO = bytes(2 * AMOSTRAS_BLOCO)


def _prever_com(notas):
    notas = iter(notas)
    chamadas = []

    def prever(audio):
        chamadas.append(audio)
        return next(notas)

    return prever, chamadas


class TestAguardarAtivacao(unittest.TestCase):
    def test_devolve_a_nota_ao_passar_do_limiar(self):
        prever, _ = _prever_com([0.1, 0.5, 0.9])
        self.assertEqual(aguardar_ativacao(iter([BLOCO] * 3), prever), 0.9)

    def test_para_no_primeiro_bloco_acima_do_limiar(self):
        prever, chamadas = _prever_com([0.1, 0.8, 0.9, 0.9, 0.9])
        aguardar_ativacao(iter([BLOCO] * 5), prever)
        self.assertEqual(len(chamadas), 2)

    def test_sem_ativacao_devolve_none(self):
        prever, _ = _prever_com([0.2, 0.3, 0.69])
        self.assertIsNone(aguardar_ativacao(iter([BLOCO] * 3), prever))

    def test_nota_igual_ao_limiar_ativa(self):
        prever, _ = _prever_com([0.70])
        self.assertEqual(aguardar_ativacao(iter([BLOCO]), prever), 0.70)

    def test_converte_bytes_em_vetor_int16(self):
        prever, chamadas = _prever_com([0.9])
        aguardar_ativacao(iter([BLOCO]), prever)
        self.assertEqual(chamadas[0].dtype, np.int16)
        self.assertEqual(chamadas[0].size, AMOSTRAS_BLOCO)


class TestEsvaziar(unittest.TestCase):
    def test_alimenta_silencio_vinte_vezes_por_padrao(self):
        prever, chamadas = _prever_com([0.0] * 20)
        esvaziar(prever)
        self.assertEqual(len(chamadas), 20)
        self.assertTrue(all(not bloco.any() for bloco in chamadas))
        self.assertTrue(all(bloco.size == AMOSTRAS_BLOCO for bloco in chamadas))

    def test_quantidade_customizada(self):
        prever, chamadas = _prever_com([0.0] * 3)
        esvaziar(prever, blocos=3)
        self.assertEqual(len(chamadas), 3)


if __name__ == "__main__":
    unittest.main()
