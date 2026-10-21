import unittest
from pathlib import Path

from leonidas.apps.indice import App
from leonidas.janelas.alvo import janelas_do_app, resolver, resolver_ativa
from leonidas.janelas.listagem import Janela


def _app(id_: str, nome: str, wm_class: str, termos: tuple[str, ...]) -> App:
    return App(id_, nome, Path("/x.desktop"), termos, wm_class)


def _janela(id_: str, wm_class: str) -> Janela:
    return Janela(id_, 0, wm_class, "")


ZED = _app("dev.zed.Zed", "Zed", "", ("zed",))
CHROME = _app("google-chrome", "Google Chrome", "google-chrome", ("google chrome", "chrome"))
TERMINAL = _app("org.gnome.Terminal", "Terminal", "Gnome-terminal", ("terminal",))
CHROMIUM = _app("chromium", "Chromium", "", ("chromium",))
INDICE = [ZED, CHROME, TERMINAL, CHROMIUM]

J_ZED_1 = _janela("0x02600001", "dev.zed.Zed.dev.zed.Zed")
J_ZED_2 = _janela("0x0260001a", "dev.zed.Zed.dev.zed.Zed")
J_CHROME = _janela("0x03600004", "google-chrome.Google-chrome")
J_TERM = _janela("0x04a0000a", "org.gnome.Terminal.Gnome-terminal")
J_SHELL = _janela("0x01c00004", "gnome-shell.Gnome-shell")
JANELAS = [J_ZED_1, J_CHROME, J_ZED_2, J_TERM, J_SHELL]


class TestCasamento(unittest.TestCase):
    def test_zed_casa_pelo_id_e_acha_duas_janelas(self):
        self.assertEqual(janelas_do_app(ZED, JANELAS), (J_ZED_1, J_ZED_2))

    def test_terminal_casa_pelo_wm_class(self):
        self.assertEqual(janelas_do_app(TERMINAL, JANELAS), (J_TERM,))

    def test_chromium_nao_casa_com_chrome(self):
        self.assertEqual(janelas_do_app(CHROMIUM, JANELAS), ())

    def test_gnome_shell_nunca_e_alvo(self):
        for app in INDICE:
            self.assertNotIn(J_SHELL, janelas_do_app(app, JANELAS))


class TestResolver(unittest.TestCase):
    def test_app_aberto(self):
        alvo = resolver("zed", INDICE, JANELAS)
        self.assertEqual(alvo.app, ZED)
        self.assertEqual(len(alvo.janelas), 2)

    def test_app_conhecido_mas_fechado(self):
        alvo = resolver("zed", INDICE, [J_CHROME])
        self.assertEqual(alvo.app, ZED)
        self.assertEqual(alvo.janelas, ())

    def test_app_desconhecido(self):
        self.assertIsNone(resolver("calculadora", INDICE, JANELAS).app)

    def test_minimo_alto_recusa_grafia_aproximada(self):
        self.assertEqual(resolver("zede", INDICE, JANELAS).app, ZED)
        self.assertIsNone(resolver("zede", INDICE, JANELAS, minimo=0.9).app)

    def test_janela_ativa(self):
        self.assertEqual(resolver_ativa(JANELAS, "0x03600004"), (J_CHROME,))
        self.assertEqual(resolver_ativa(JANELAS, None), ())


if __name__ == "__main__":
    unittest.main()