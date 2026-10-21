import unittest

from leonidas.janelas.listagem import interpretar_linha, interpretar_saida

SAIDA = """\
0x02600001  0 dev.zed.Zed.dev.zed.Zed  paulomelo-pc Reabilita360, MiniDOOM — test_apps.py
0x03600004 -1 google-chrome.Google-chrome  paulomelo-pc Reiniciar projeto - Google Chrome
0x04a0000a  0 org.gnome.Terminal.Gnome-terminal  paulomelo-pc paulomelo@paulomelo-pc: ~/leonidas
0x05000001  0 org.gnome.Nautilus.org.gnome.Nautilus  paulomelo-pc
linha quebrada
"""


class TestListagem(unittest.TestCase):
    def test_wm_class_com_pontos_fica_inteira(self):
        janela = interpretar_linha(SAIDA.splitlines()[0])
        self.assertEqual(janela.wm_class, "dev.zed.Zed.dev.zed.Zed")

    def test_linha_completa_preserva_titulo_com_espacos(self):
        janela = interpretar_linha(SAIDA.splitlines()[1])
        self.assertEqual(janela.id, "0x03600004")
        self.assertEqual(janela.desktop, -1)
        self.assertEqual(janela.titulo, "Reiniciar projeto - Google Chrome")

    def test_janela_sem_titulo(self):
        janela = interpretar_linha(SAIDA.splitlines()[3])
        self.assertEqual(janela.titulo, "")

    def test_linha_invalida(self):
        self.assertIsNone(interpretar_linha("linha quebrada"))
        self.assertIsNone(interpretar_linha("0x1 abc a.B host titulo"))

    def test_saida_completa_ignora_linhas_invalidas(self):
        self.assertEqual(len(interpretar_saida(SAIDA)), 4)


if __name__ == "__main__":
    unittest.main()