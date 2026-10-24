import io
import struct
import unittest
from itertools import islice

from leonidas.voz import microfone
from leonidas.voz.calibracao import calibrar
from leonidas.voz.detector import ParametrosFala
from leonidas.voz.gravacao import gravar_frase

TAXA = 100
CHUNK = 0.1  # 10 amostras = 20 bytes por bloco


def _pcm(valor: int, n: int = 10) -> bytes:
    return struct.pack(f"<{n}h", *([valor, -valor] * (n // 2)))


class ProcessoFalso:
    def __init__(self, dados: bytes):
        self.stdout = io.BytesIO(dados)
        self.terminado = False

    def poll(self):
        return 0 if self.terminado else None

    def terminate(self):
        self.terminado = True

    def kill(self):
        self.terminado = True

    def wait(self, timeout=None):
        return 0


def _abrir(processo):
    return lambda *args, **kwargs: processo


class TestMicrofone(unittest.TestCase):
    def test_blocos_com_o_tamanho_certo(self):
        processo = ProcessoFalso(_pcm(1) * 3)
        with microfone.capturar(TAXA, CHUNK, abrir=_abrir(processo)) as blocos:
            lidos = list(islice(blocos, 3))
        self.assertEqual([len(b) for b in lidos], [20, 20, 20])

    def test_fim_do_fluxo_levanta_erro(self):
        processo = ProcessoFalso(_pcm(1))
        with microfone.capturar(TAXA, CHUNK, abrir=_abrir(processo)) as blocos:
            next(blocos)
            with self.assertRaises(RuntimeError):
                next(blocos)

    def test_encerra_o_processo_ao_sair(self):
        processo = ProcessoFalso(_pcm(1))
        with microfone.capturar(TAXA, CHUNK, abrir=_abrir(processo)):
            pass
        self.assertTrue(processo.terminado)
        self.assertTrue(processo.stdout.closed)

    def test_encerra_mesmo_com_erro_no_meio(self):
        processo = ProcessoFalso(_pcm(1))
        with self.assertRaises(ValueError):
            with microfone.capturar(TAXA, CHUNK, abrir=_abrir(processo)):
                raise ValueError("falha do chamador")
        self.assertTrue(processo.terminado)

    def test_arecord_ausente_vira_erro_claro(self):
        def abrir(*args, **kwargs):
            raise FileNotFoundError("arecord")

        with self.assertRaises(RuntimeError):
            with microfone.capturar(TAXA, CHUNK, abrir=abrir):
                pass


class TestCalibrar(unittest.TestCase):
    def test_ignora_a_estabilizacao(self):
        blocos = iter([_pcm(5000)] * 3 + [_pcm(1000)] * 5)
        limiar = calibrar(blocos, CHUNK, estabilizacao_s=0.3, medicao_s=0.5)
        self.assertEqual(limiar, 2000.0)  # 2 x mediana (1000)

    def test_ambiente_silencioso_usa_o_minimo(self):
        blocos = iter([_pcm(50)] * 8)
        limiar = calibrar(blocos, CHUNK, estabilizacao_s=0.3, medicao_s=0.5)
        self.assertEqual(limiar, 300.0)


class TestGravarFrase(unittest.TestCase):
    def _parametros(self):
        return ParametrosFala(
            limiar=100.0,
            chunk_s=CHUNK,
            silencio_para_parar_s=0.3,  # 3 blocos
            pre_roll_s=0.2,  # 2 blocos
            espera_s=1.0,  # 10 blocos
            fala_maxima_s=5.0,
        )

    def test_grava_a_frase_com_pre_roll(self):
        blocos = iter([_pcm(10)] * 12 + [_pcm(1000)] * 4 + [_pcm(10)] * 5)
        audio = gravar_frase(blocos, self._parametros())
        self.assertEqual(len(audio), 8 * 20)  # 2 de pré-roll + 3 de fala + 3 de silêncio

    def test_sem_fala_devolve_none(self):
        blocos = iter([_pcm(10)] * 20)
        self.assertIsNone(gravar_frase(blocos, self._parametros()))
