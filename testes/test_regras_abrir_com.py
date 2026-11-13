import unittest

from leonidas.router import interpretar


class TestRegrasAbrirCom(unittest.TestCase):
    def test_abrir_com(self):
        casos = {
            "Abra a pasta Leonidas no Zed": ("pasta", "leonidas no zed"),
            "Abre o arquivo relatório com o Zed.": ("arquivo", "relatorio com o zed"),
            "Abrir a pasta fotos na galeria": ("pasta", "fotos na galeria"),
        }
        for texto, (tipo, resto) in casos.items():
            with self.subTest(texto=texto):
                achou = interpretar(texto)
                self.assertEqual(achou.skill, "abrir_com")
                self.assertEqual(achou.argumentos, {"tipo": tipo, "resto": resto})

    def test_regras_antigas_continuam(self):
        self.assertEqual(interpretar("Abra a pasta Downloads").skill, "abrir_pasta")
        self.assertEqual(interpretar("Abra o arquivo relatório").skill, "abrir_arquivo")
        self.assertEqual(interpretar("Abra o Zed").skill, "abrir_app")
