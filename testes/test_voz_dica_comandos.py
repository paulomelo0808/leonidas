import unittest

from leonidas.voz.dica import VERBOS, montar_dica
from leonidas.voz.transcrever import repete_a_dica

APPS = ["Chrome", "Spotify", "Zed", "Bruno", "Calculadora", "WhatsApp Desktop"]


class DicaComandosTest(unittest.TestCase):
    def test_palavras_dos_comandos_sobrevivem_ao_limite(self):
        dica = montar_dica(APPS, limite=len(VERBOS) + 3)  # sem espaço para apps
        for palavra in ("git status", "Leonidas", "README", "requirements"):
            self.assertIn(palavra, dica)

    def test_frases_reais_nao_viram_eco(self):
        dica = montar_dica(APPS)
        frases = (
            "Git status.",
            "Git status Leonidas.",
            "Git status do Leonidas.",
            "O que diz o requirements do Leonidas?",
            "O que diz o README do Leonidas?",
        )
        for frase in frases:
            with self.subTest(frase=frase):
                self.assertFalse(repete_a_dica(frase, dica))