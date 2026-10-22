import unittest
from unittest.mock import patch

from leonidas.janelas.acoes import MODELOS, comandos, executar
from leonidas.janelas.listagem import Janela
from leonidas.janelas.verbos import GERUNDIO, VERBOS

JANELA = Janela("0x0000000a", 0, "app.App", "")


class TestComandos(unittest.TestCase):
    def test_maximizar_maximiza_e_ativa(self):
        self.assertEqual(
            comandos("maximizar", JANELA),
            [
                ["wmctrl", "-i", "-r", "0x0000000a", "-b", "add,maximized_vert,maximized_horz"],
                ["wmctrl", "-i", "-a", "0x0000000a"],
            ],
        )

    def test_minimizar_usa_id_decimal(self):
        self.assertEqual(
            comandos("minimizar", JANELA),
            [["xdotool", "windowminimize", "10"]],
        )

    def test_restaurar_desmaximiza_e_ativa(self):
        self.assertEqual(
            comandos("restaurar", JANELA),
            [
                ["wmctrl", "-i", "-r", "0x0000000a", "-b", "remove,maximized_vert,maximized_horz"],
                ["wmctrl", "-i", "-a", "0x0000000a"],
            ],
        )

    def test_todo_verbo_tem_comando_e_gerundio(self):
        for acao in set(VERBOS.values()):
            self.assertIn(acao, MODELOS)
            self.assertIn(acao, GERUNDIO)

        def test_fechar_pede_fechamento_educado(self):
            self.assertEqual(
                comandos("fechar", JANELA),
                [["wmctrl", "-i", "-c", "0x0000000a"]],
            )


class TestExecutar(unittest.TestCase):
    @patch("leonidas.janelas.acoes._rodar", return_value=True)
    def test_sucesso_em_todas_as_janelas(self, rodar):
        self.assertTrue(executar("minimizar", [JANELA, JANELA]))
        self.assertEqual(rodar.call_count, 2)

    @patch("leonidas.janelas.acoes._rodar", side_effect=[False, True])
    def test_tenta_todos_os_comandos_mesmo_com_falha(self, rodar):
        self.assertFalse(executar("restaurar", [JANELA]))
        self.assertEqual(rodar.call_count, 2)


if __name__ == "__main__":
    unittest.main()