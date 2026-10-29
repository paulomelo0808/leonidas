import tempfile
import unittest
from pathlib import Path

from leonidas.apps.indice import App, _classe_do_exec, criar_app
from leonidas.janelas.alvo import janelas_do_app
from leonidas.janelas.listagem import Janela


def _app(conteudo: str) -> App:
    with tempfile.TemporaryDirectory() as pasta:
        caminho = Path(pasta) / "org.gnome.Calculator.desktop"
        caminho.write_text(
            f"[Desktop Entry]\nType=Application\nName=Calculator\n{conteudo}\n"
        )
        return criar_app(caminho)


class TestClasseDoExec(unittest.TestCase):
    def test_nome_do_executavel(self):
        self.assertEqual(_classe_do_exec("gnome-calculator"), "gnome-calculator")

    def test_caminho_absoluto_e_argumentos(self):
        self.assertEqual(_classe_do_exec("/usr/bin/foo --novo %U"), "foo")

    def test_empacotador_nao_diz_nada_sobre_a_janela(self):
        self.assertEqual(_classe_do_exec("flatpak run org.x.App"), "")
        self.assertEqual(_classe_do_exec("env FOO=1 app"), "")

    def test_vazio_ou_invalido(self):
        self.assertEqual(_classe_do_exec(""), "")
        self.assertEqual(_classe_do_exec("foo 'aberto"), "")


class TestClasseDoApp(unittest.TestCase):
    def test_sem_startupwmclass_usa_o_exec(self):
        self.assertEqual(_app("Exec=gnome-calculator").wm_class, "gnome-calculator")

    def test_startupwmclass_tem_prioridade(self):
        app = _app("Exec=gnome-calculator\nStartupWMClass=Outra")
        self.assertEqual(app.wm_class, "Outra")

    def test_janela_da_calculadora_casa_com_o_app(self):
        app = _app("Exec=gnome-calculator")
        janela = Janela(
            "0x01800004", 0, "gnome-calculator.gnome-calculator", "Calculadora"
        )
        self.assertEqual(janelas_do_app(app, [janela]), (janela,))


if __name__ == "__main__":
    unittest.main()
