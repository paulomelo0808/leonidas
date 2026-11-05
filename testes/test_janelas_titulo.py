
import unittest

from leonidas.janelas.listagem import Janela
from leonidas.janelas.titulo import LIMITE, nome_curto

CHROME = "google-chrome.Google-chrome"
ZED = "dev.zed.Zed.dev.zed.Zed"


def _janela(wm_class, titulo):
    return Janela("0x01", 0, wm_class, titulo)


class TestNomeCurto(unittest.TestCase):
    def test_navegador_usa_o_site(self):
        janela = _janela(CHROME, "Fulano canta - YouTube - Google Chrome")
        self.assertEqual(nome_curto(janela, "Google Chrome"), "YouTube")

    def test_navegador_ignora_contador_de_notificacoes(self):
        janela = _janela(CHROME, "(3) Caixa de entrada - Gmail - Google Chrome")
        self.assertEqual(nome_curto(janela, "Google Chrome"), "Gmail")

    def test_navegador_so_com_o_nome_do_app_nao_diz_nada(self):
        self.assertIsNone(
            nome_curto(_janela(CHROME, "Google Chrome"), "Google Chrome")
        )

    def test_editor_usa_o_projeto(self):
        janela = _janela(ZED, "Reabilita360, leonidas — assistente.py")
        self.assertEqual(nome_curto(janela, "Zed"), "Reabilita360, leonidas")

    def test_editor_sem_arquivo(self):
        self.assertEqual(nome_curto(_janela(ZED, "leonidas"), "Zed"), "leonidas")

    def test_app_fora_da_lista_nao_cita_titulo(self):
        janela = _janela(
            "org.gnome.Terminal.Gnome-terminal",
            "paulomelo@paulomelo-pc: ~/leonidas",
        )
        self.assertIsNone(nome_curto(janela, "Terminal"))

    def test_titulo_vazio(self):
        self.assertIsNone(nome_curto(_janela(ZED, ""), "Zed"))

    def test_corta_titulo_longo(self):
        nome = nome_curto(_janela(ZED, "palavra " * 20 + "— arquivo.py"), "Zed")
        self.assertLessEqual(len(nome), LIMITE)


if __name__ == "__main__":
    unittest.main()
