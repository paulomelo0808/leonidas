import threading
import unittest

from leonidas import perguntas
from leonidas.voz.interrupcao import esperar_ouvindo

BLOCO = bytes(2560)


def sem_fim():
    while True:
        yield BLOCO


class TestEsperarOuvindo(unittest.TestCase):
    def test_devolve_o_resultado_quando_ninguem_chama(self):
        valor = esperar_ouvindo(lambda: 42, sem_fim(), lambda _a: 0.0, 0.5)
        self.assertEqual(valor, 42)

    def test_chamar_o_leo_interrompe_sem_esperar_o_modelo(self):
        solta = threading.Event()
        self.addCleanup(solta.set)
        with self.assertRaises(perguntas.Interrompido):
            esperar_ouvindo(solta.wait, sem_fim(), lambda _a: 0.9, 0.5)

    def test_erro_do_trabalho_chega_a_quem_espera(self):
        def falha():
            raise OSError("sem Ollama")

        with self.assertRaises(OSError):
            esperar_ouvindo(falha, sem_fim(), lambda _a: 0.0, 0.5)

    def test_resposta_interrompida_vira_parei_e_nao_e_guardada(self):
        def interrompe(_trabalho):
            raise perguntas.Interrompido

        guardadas = []
        antes = perguntas.esperar, perguntas.guardar, perguntas.ao_pensar
        self.addCleanup(lambda: (
            setattr(perguntas, "esperar", antes[0]),
            setattr(perguntas, "guardar", antes[1]),
            setattr(perguntas, "ao_pensar", antes[2])))
        perguntas.esperar, perguntas.ao_pensar = interrompe, None
        perguntas.guardar = lambda *a: guardadas.append(a)

        self.assertEqual(perguntas.responder("o que é", avisar=True), perguntas.PAREI)
        self.assertEqual(guardadas, [])


if __name__ == "__main__":
    unittest.main()
