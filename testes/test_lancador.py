import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas.apps import lancador
from leonidas.apps.indice import App

APP = App("obsidian", "Obsidian", Path("/usr/share/applications/obsidian.desktop"), ("obsidian",))


class TestLancar(unittest.TestCase):
    def test_abre_em_scope_proprio(self):
        with patch.object(lancador.shutil, "which", return_value="/usr/bin/systemd-run"), \
                patch.object(lancador.subprocess, "run") as rodar:
            self.assertTrue(lancador.lancar(APP))
        comando = rodar.call_args.args[0]
        self.assertEqual(comando[:4], ["systemd-run", "--user", "--scope", "--quiet"])
        self.assertEqual(comando[-3:], ["gio", "launch", str(APP.caminho)])

    def test_sem_systemd_run_lanca_direto(self):
        with patch.object(lancador.shutil, "which", return_value=None), \
                patch.object(lancador.subprocess, "run") as rodar:
            self.assertTrue(lancador.lancar(APP))
        self.assertEqual(rodar.call_args.args[0], ["gio", "launch", str(APP.caminho)])

    def test_falha_devolve_false(self):
        with patch.object(lancador.shutil, "which", return_value=None), \
                patch.object(lancador.subprocess, "run", side_effect=OSError):
            self.assertFalse(lancador.lancar(APP))