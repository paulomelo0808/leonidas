import unittest

from leonidas.voz.limpeza import limpar_transcricao
from leonidas.voz.transcrever import DICA_PADRAO, Transcritor, repete_a_dica

PCM = bytes(3200)


class _Segmento:
    def __init__(self, texto):
        self.text = texto


class _ModeloFalso:
    """Devolve um texto com dica e outro sem dica, e anota as chamadas."""

    def __init__(self, com_dica, sem_dica):
        self._com_dica = com_dica
        self._sem_dica = sem_dica
        self.dicas = []

    def transcribe(self, audio, language, initial_prompt, beam_size=None):
        self.dicas.append(initial_prompt)
        texto = self._com_dica if initial_prompt else self._sem_dica
        return [_Segmento(texto)], None


def _transcritor(com_dica, sem_dica):
    modelo = _ModeloFalso(com_dica, sem_dica)
    return Transcritor(carregar=lambda nome: modelo), modelo


class TestEcoRepetido(unittest.TestCase):
    def test_repeticao_em_sequencia_nao_esconde_o_eco(self):
        texto = "Abra, feche, maximize, restaure, restaure, restaure."
        self.assertTrue(repete_a_dica(texto, DICA_PADRAO))


class TestRetentativaSemDica(unittest.TestCase):
    def test_eco_com_dica_refaz_sem_dica_e_devolve_a_fala(self):
        transcritor, modelo = _transcritor("Abra, feche, maximize, restaure.", "Sim.")
        self.assertEqual(transcritor.transcrever(PCM, DICA_PADRAO), "Sim.")
        self.assertEqual(modelo.dicas, [DICA_PADRAO, None])

    def test_eco_nas_duas_tentativas_devolve_vazio(self):
        eco = "Abra, feche, maximize, restaure."
        transcritor, _ = _transcritor(eco, eco)
        self.assertEqual(transcritor.transcrever(PCM, DICA_PADRAO), "")

    def test_texto_normal_usa_uma_chamada_so(self):
        transcritor, modelo = _transcritor("Abra o Chrome.", "outra coisa")
        self.assertEqual(transcritor.transcrever(PCM, DICA_PADRAO), "Abra o Chrome.")
        self.assertEqual(len(modelo.dicas), 1)

    def test_sem_dica_nao_tenta_de_novo(self):
        transcritor, modelo = _transcritor("x", "Sim.")
        self.assertEqual(transcritor.transcrever(PCM, ""), "Sim.")
        self.assertEqual(modelo.dicas, [None])


class TestHesitacao(unittest.TestCase):
    def test_hum_e_descartado(self):
        self.assertEqual(limpar_transcricao("Hum."), "")

    def test_frase_com_hum_no_meio_fica(self):
        self.assertEqual(limpar_transcricao("Hum, abra o Chrome."), "Hum abra o Chrome.")


if __name__ == "__main__":
    unittest.main()
