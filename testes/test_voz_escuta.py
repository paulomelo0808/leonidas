import io
import unittest

from leonidas.voz.escuta import Escuta

TAMANHO = 2560  # 1280 amostras int16 (0,08 s a 16 kHz)
A, B, C, D, E = (bytes([n]) * TAMANHO for n in range(1, 6))


class _Processo:
    def __init__(self, dados):
        self.stdout = io.BytesIO(dados)
        self.terminado = False

    def poll(self):
        return 0 if self.terminado else None

    def terminate(self):
        self.terminado = True

    def wait(self, timeout=None):
        return 0

    def kill(self):
        self.terminado = True


def _escuta_com(dados, **extras):
    processo = _Processo(dados)
    escuta = Escuta(abrir=lambda comando, **_: processo, **extras)
    return escuta, processo


class TestEscuta(unittest.TestCase):
    def test_entrega_os_blocos_na_ordem_e_avisa_o_fim(self):
        escuta, _ = _escuta_com(A + B + C)
        escuta.iniciar()
        self.assertTrue(escuta.esperar_fim())
        blocos = escuta.blocos()
        self.assertEqual([next(blocos) for _ in range(3)], [A, B, C])
        with self.assertRaises(RuntimeError):
            next(blocos)

    def test_descartar_esvazia_a_fila(self):
        escuta, _ = _escuta_com(A + B + C)
        escuta.iniciar()
        escuta.esperar_fim()
        escuta.descartar()
        with self.assertRaises(RuntimeError):
            next(escuta.blocos())

    def test_fila_cheia_perde_os_mais_antigos(self):
        escuta, _ = _escuta_com(A + B + C + D + E, maximo_blocos=2)
        escuta.iniciar()
        escuta.esperar_fim()
        blocos = escuta.blocos()
        self.assertEqual([next(blocos), next(blocos)], [D, E])

    def test_fecha_o_arecord_ao_terminar(self):
        escuta, processo = _escuta_com(A)
        escuta.iniciar()
        escuta.esperar_fim()
        self.assertTrue(processo.terminado)

    def test_erro_ao_abrir_chega_ao_consumidor(self):
        def abrir(comando, **_):
            raise OSError("sem arecord")

        escuta = Escuta(abrir=abrir)
        escuta.iniciar()
        escuta.esperar_fim()
        with self.assertRaises(RuntimeError):
            next(escuta.blocos())

    def test_usado_como_contexto_para_ao_sair(self):
        escuta, processo = _escuta_com(A)
        with escuta:
            escuta.esperar_fim()
        self.assertTrue(processo.terminado)


if __name__ == "__main__":
    unittest.main()
