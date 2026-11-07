import subprocess
import tempfile
import unittest
from pathlib import Path

from leonidas.arquivos.abrir import abrir, comando
from leonidas.arquivos.acoes import ErroAcao


class TestAbrir(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.home = self.raiz / "home"
        self.home.mkdir()
        self.arquivo = self.home / "nota.txt"
        self.arquivo.write_text("oi")

    def test_comando_com_scope(self):
        self.assertEqual(
            comando(self.arquivo, True),
            [
                "systemd-run", "--user", "--scope", "--quiet", "--collect",
                "--", "gio", "open", str(self.arquivo),
            ],
        )

    def test_comando_sem_scope(self):
        self.assertEqual(
            comando(self.arquivo, False), ["gio", "open", str(self.arquivo)]
        )

    def test_abre_arquivo_sem_shell(self):
        chamadas = []
        abrir(
            self.arquivo,
            self.home,
            rodar=lambda cmd, **kw: chamadas.append((cmd, kw)),
        )
        cmd, kw = chamadas[0]
        self.assertEqual(cmd[-3:], ["gio", "open", str(self.arquivo)])
        self.assertNotIn("shell", kw)
        self.assertTrue(kw["start_new_session"])

    def test_abre_pasta(self):
        pasta = self.home / "Downloads"
        pasta.mkdir()
        chamadas = []
        abrir(pasta, self.home, rodar=lambda cmd, **kw: chamadas.append(cmd))
        self.assertEqual(chamadas[0][-1], str(pasta))

    def test_fora_da_home_nem_chama(self):
        fora = self.raiz / "fora.txt"
        fora.write_text("x")
        chamadas = []
        with self.assertRaises(ErroAcao):
            abrir(fora, self.home, rodar=lambda *a, **k: chamadas.append(a))
        self.assertEqual(chamadas, [])

    def test_inexistente(self):
        with self.assertRaises(ErroAcao):
            abrir(self.home / "nada.txt", self.home, rodar=lambda *a, **k: None)

    def test_atalho_de_programa_bloqueado(self):
        atalho = self.home / "app.desktop"
        atalho.write_text("[Desktop Entry]")
        chamadas = []
        with self.assertRaises(ErroAcao):
            abrir(atalho, self.home, rodar=lambda *a, **k: chamadas.append(a))
        self.assertEqual(chamadas, [])

    def test_falha_do_gio(self):
        def falso(*a, **k):
            raise subprocess.CalledProcessError(1, "gio")

        with self.assertRaises(ErroAcao):
            abrir(self.arquivo, self.home, rodar=falso)

    def test_tempo_esgotado(self):
        def falso(*a, **k):
            raise subprocess.TimeoutExpired("gio", 1)

        with self.assertRaises(ErroAcao):
            abrir(self.arquivo, self.home, rodar=falso)


if __name__ == "__main__":
    unittest.main()