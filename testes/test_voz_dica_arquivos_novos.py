import unittest

from leonidas.voz.dica import LIMITE_CARACTERES, VERBOS, montar_dica


class TestDicaArquivosNovos(unittest.TestCase):
    def test_tem_os_verbos_novos(self):
        palavras = {p.casefold() for p in VERBOS.split(", ")}
        for palavra in ("crie", "renomeie", "compacte", "extraia", "recupere", "esvazie", "lixeira"):
            with self.subTest(palavra=palavra):
                self.assertIn(palavra, palavras)

    def test_dica_continua_dentro_do_limite(self):
        dica = montar_dica(["Chrome", "Spotify", "Zed", "Obsidian"])
        self.assertLessEqual(len(dica), LIMITE_CARACTERES)
        self.assertIn("Chrome", dica)