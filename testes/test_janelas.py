import unittest

from leonidas.janelas.listagem import interpretar_linha, interpretar_saida

SAIDA = """\
0x03a00003  0 zed.dev.Zed  paulomelo-pc Leonidas — Zed
0x04200003  1 google-chrome.Google-chrome  paulomelo-pc Nova guia - Google Chrome
0x01c00004 -1 gnome-shell.Gnome-shell  paulomelo-pc GNOME Shell
0x05000001  0 gnome-terminal-server.Gnome-terminal  paulomelo-pc
linha quebrada
"""


class TestListagem(unittest.TestCase):
    def test_linha_completa_preserva_titulo_com_espacos(self):
        janela = interpretar_linha(SAIDA.splitlines()[1])
        self.assertEqual(janela.id, "0x04200003")
        self.assertEqual(janela.desktop, 1)
        self.assertEqual(janela.titulo, "Nova guia - Google Chrome")

    def test_janela_sem_titulo(self):
        janela = interpretar_linha(SAIDA.splitlines()[3])
        self.assertEqual(janela.titulo, "")

    def test_linha_invalida(self):
        self.assertIsNone(interpretar_linha("linha quebrada"))
        self.assertIsNone(interpretar_linha("0x1 abc a.B host titulo"))

    def test_instancia_e_classe(self):
        janela = interpretar_linha(SAIDA.splitlines()[0])
        self.assertEqual(janela.instancia, "zed")
        self.assertEqual(janela.classe, "dev.Zed")

    def test_saida_completa_ignora_linhas_invalidas(self):
        janelas = interpretar_saida(SAIDA)
        self.assertEqual(len(janelas), 4)
        self.assertEqual(janelas[2].desktop, -1)


if __name__ == "__main__":
    unittest.main()