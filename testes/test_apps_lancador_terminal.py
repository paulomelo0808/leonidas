import subprocess
import unittest
from pathlib import Path
from unittest import mock

from leonidas.apps import lancador


class TestTerminal(unittest.TestCase):
    def test_comando_com_pasta_com_espaco(self):
        with mock.patch.object(lancador.shutil, "which", return_value=None):
            self.assertEqual(
                lancador.comando_terminal(Path("/home/u/Meus Projetos")),
                ["gnome-terminal", "--working-directory=/home/u/Meus Projetos"],
            )

    def test_em_scope_proprio(self):
        with mock.patch.object(lancador.shutil, "which", return_value="/usr/bin/systemd-run"):
            comando = lancador.comando_terminal(Path("/home/u/p"))
        self.assertEqual(comando[0], "systemd-run")
        self.assertEqual(comando[-2:], ["gnome-terminal", "--working-directory=/home/u/p"])

    def test_lancar_terminal(self):
        with mock.patch.object(lancador.subprocess, "run") as rodar, mock.patch.object(
            lancador.shutil, "which", return_value=None
        ):
            self.assertTrue(lancador.lancar_terminal(Path("/home/u/p")))
        self.assertEqual(rodar.call_args.args[0][-1], "--working-directory=/home/u/p")

    def test_falha_ao_lancar(self):
        with mock.patch.object(lancador.subprocess, "run", side_effect=OSError):
            self.assertFalse(lancador.lancar_terminal(Path("/home/u/p")))
        with mock.patch.object(
            lancador.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 10)
        ):
            self.assertFalse(lancador.lancar_terminal(Path("/home/u/p")))
