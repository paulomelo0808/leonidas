import unittest
from pathlib import Path
from unittest import mock

from leonidas.apps import lancador
from leonidas.apps.indice import App

APP = App("zed", "Zed", Path("/usr/share/applications/zed.desktop"), ("zed",))


class TestComando(unittest.TestCase):
    def test_sem_arquivos_continua_igual(self):
        with mock.patch.object(lancador.shutil, "which", return_value=None):
            self.assertEqual(
                lancador._comando(APP),
                ["gio", "launch", "/usr/share/applications/zed.desktop"],
            )

    def test_arquivos_vao_no_fim(self):
        with mock.patch.object(lancador.shutil, "which", return_value="/usr/bin/systemd-run"):
            comando = lancador._comando(APP, (Path("/home/u/a b.txt"),))
        self.assertEqual(comando[0], "systemd-run")
        self.assertEqual(
            comando[-4:],
            ["gio", "launch", "/usr/share/applications/zed.desktop", "/home/u/a b.txt"],
        )

    def test_lancar_passa_os_arquivos(self):
        with mock.patch.object(lancador.subprocess, "run") as rodar, mock.patch.object(
            lancador.shutil, "which", return_value=None
        ):
            self.assertTrue(lancador.lancar(APP, (Path("/home/u/pasta"),)))
        self.assertEqual(rodar.call_args.args[0][-1], "/home/u/pasta")
