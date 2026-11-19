import struct
import unittest

from leonidas.voz.detector import DetectorFala, ParametrosFala
from leonidas import configuracao
from leonidas.voz.nivel import calcular_limiar, rms

LIMIAR_MINIMO = float(configuracao.atual().valor("voz.limiar_minimo"))


def _pcm(valor: int, n: int = 100) -> bytes:
    return struct.pack(f"<{n}h", *([valor, -valor] * (n // 2)))


class TestRms(unittest.TestCase):
    def test_silencio_e_zero(self):
        self.assertEqual(rms(_pcm(0)), 0.0)

    def test_mede_a_amplitude(self):
        self.assertAlmostEqual(rms(_pcm(1000)), 1000.0, delta=1.0)

    def test_ignora_componente_continuo(self):
        constante = struct.pack("<100h", *([500] * 100))
        self.assertAlmostEqual(rms(constante), 0.0, delta=0.01)

    def test_bloco_vazio(self):
        self.assertEqual(rms(b""), 0.0)

    def test_ignora_byte_sobrando(self):
        self.assertAlmostEqual(rms(_pcm(1000) + b"\x01"), 1000.0, delta=1.0)


class TestLimiar(unittest.TestCase):
    def test_sem_dados_usa_o_minimo(self):
        self.assertEqual(calcular_limiar([]), LIMIAR_MINIMO)

    def test_ambiente_silencioso_usa_o_minimo(self):
        self.assertEqual(calcular_limiar([10.0] * 10), LIMIAR_MINIMO)

    def test_ruido_alto_sobe_o_limiar(self):
        self.assertEqual(calcular_limiar([400.0] * 10), 800.0)


def _detector() -> DetectorFala:
    return DetectorFala(
        ParametrosFala(
            limiar=100.0,
            chunk_s=0.1,
            silencio_para_parar_s=0.3,  # 3 blocos
            pre_roll_s=0.2,  # 2 blocos
            espera_s=1.0,  # 10 blocos
            fala_maxima_s=2.0,  # 20 blocos
        )
    )


def _alimentar(detector, itens):
    """itens: lista de (rótulo, volume). Devolve a lista de respostas."""
    return [detector.alimentar(rotulo.encode(), volume) for rotulo, volume in itens]


class TestDetectorFala(unittest.TestCase):
    def test_sem_fala_esgota_a_espera(self):
        detector = _detector()
        respostas = _alimentar(detector, [(f"q{i}", 10.0) for i in range(10)])
        self.assertEqual(respostas, [False] * 9 + [True])
        self.assertIsNone(detector.audio())
        self.assertFalse(detector.fala_detectada)

    def test_fala_e_silencio_encerram_com_pre_roll(self):
        detector = _detector()
        itens = (
            [(f"q{i}", 10.0) for i in range(1, 6)]
            + [(f"l{i}", 500.0) for i in range(1, 5)]
            + [(f"s{i}", 10.0) for i in range(1, 4)]
        )
        respostas = _alimentar(detector, itens)
        self.assertEqual(respostas, [False] * (len(itens) - 1) + [True])
        self.assertEqual(detector.audio(), b"q5l1l2l3l4s1s2s3")

    def test_pausa_curta_no_meio_nao_encerra(self):
        detector = _detector()
        itens = [("l1", 500.0), ("s1", 10.0), ("s2", 10.0), ("l2", 500.0), ("l3", 500.0)]
        self.assertEqual(_alimentar(detector, itens), [False] * 5)

    def test_tempo_maximo_encerra(self):
        detector = _detector()
        respostas = _alimentar(detector, [(f"l{i}", 500.0) for i in range(20)])
        self.assertEqual(respostas, [False] * 19 + [True])
