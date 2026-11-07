import tempfile
import unittest
from pathlib import Path

from leonidas.arquivos.raizes import dentro_da_home, pastas_conhecidas


class TestRaizes(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"
        self.home.mkdir()

    def _user_dirs(self, texto):
        (self.home / ".config").mkdir()
        (self.home / ".config" / "user-dirs.dirs").write_text(texto)

    def test_dentro_da_home(self):
        (self.home / "a").mkdir()
        self.assertTrue(dentro_da_home(self.home / "a", self.home))

    def test_fora_da_home(self):
        self.assertFalse(dentro_da_home(Path("/etc"), self.home))

    def test_ponto_ponto_nao_escapa(self):
        self.assertFalse(dentro_da_home(self.home / ".." / "outra", self.home))

    def test_symlink_para_fora_nao_vale(self):
        fora = Path(self._tmp.name) / "fora"
        fora.mkdir()
        (self.home / "atalho").symlink_to(fora)
        self.assertFalse(dentro_da_home(self.home / "atalho", self.home))

    def test_le_user_dirs(self):
        (self.home / "Documentos").mkdir()
        (self.home / "Downloads").mkdir()
        self._user_dirs(
            'XDG_DOCUMENTS_DIR="$HOME/Documentos"\n'
            'XDG_DOWNLOAD_DIR="$HOME/Downloads"\n'
        )
        pastas = pastas_conhecidas(self.home)
        self.assertEqual(pastas["documentos"], self.home / "Documentos")
        self.assertEqual(pastas["downloads"], self.home / "Downloads")
        self.assertEqual(pastas["download"], self.home / "Downloads")

    def test_ignora_pasta_inexistente_e_a_propria_home(self):
        self._user_dirs(
            'XDG_MUSIC_DIR="$HOME/Musicas"\n'
            'XDG_DESKTOP_DIR="$HOME/"\n'
        )
        pastas = pastas_conhecidas(self.home)
        self.assertNotIn("musicas", pastas)
        self.assertNotIn("area de trabalho", pastas)

    def test_sem_user_dirs_so_tem_a_home(self):
        self.assertEqual(
            set(pastas_conhecidas(self.home)), {"home", "pasta pessoal", "pessoal"}
        )


if __name__ == "__main__":
    unittest.main()
