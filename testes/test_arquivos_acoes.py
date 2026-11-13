import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from leonidas.arquivos.acoes import (
    ErroAcao, copiar, criar_arquivo, criar_pasta, lixeira, mover, renomear,
)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.home = self.raiz / "home"
        self.home.mkdir()
        self.origem_dir = self.home / "A"
        self.destino_dir = self.home / "B"
        self.origem_dir.mkdir()
        self.destino_dir.mkdir()
        self.arquivo = self.origem_dir / "nota.txt"
        self.arquivo.write_text("oi")


class TestCopiar(Base):
    def test_copia_arquivo(self):
        destino = copiar(self.arquivo, self.destino_dir, self.home)
        self.assertEqual(destino, self.destino_dir / "nota.txt")
        self.assertEqual(destino.read_text(), "oi")
        self.assertTrue(self.arquivo.exists())

    def test_copia_pasta_com_conteudo(self):
        destino = copiar(self.origem_dir, self.destino_dir, self.home)
        self.assertEqual((destino / "nota.txt").read_text(), "oi")

    def test_nao_sobrescreve(self):
        (self.destino_dir / "nota.txt").write_text("outro")
        with self.assertRaises(ErroAcao):
            copiar(self.arquivo, self.destino_dir, self.home)
        self.assertEqual((self.destino_dir / "nota.txt").read_text(), "outro")

    def test_pasta_dentro_dela_mesma(self):
        filha = self.origem_dir / "filha"
        filha.mkdir()
        with self.assertRaises(ErroAcao):
            copiar(self.origem_dir, filha, self.home)

    def test_destino_fora_da_home(self):
        fora = self.raiz / "fora"
        fora.mkdir()
        with self.assertRaises(ErroAcao):
            copiar(self.arquivo, fora, self.home)

    def test_origem_fora_da_home(self):
        fora = self.raiz / "fora.txt"
        fora.write_text("x")
        with self.assertRaises(ErroAcao):
            copiar(fora, self.destino_dir, self.home)

    def test_destino_inexistente(self):
        with self.assertRaises(ErroAcao):
            copiar(self.arquivo, self.home / "nada", self.home)

    def test_origem_inexistente(self):
        with self.assertRaises(ErroAcao):
            copiar(self.home / "sumiu.txt", self.destino_dir, self.home)


class TestMover(Base):
    def test_move_arquivo(self):
        destino = mover(self.arquivo, self.destino_dir, self.home)
        self.assertEqual(destino.read_text(), "oi")
        self.assertFalse(self.arquivo.exists())

    def test_nao_sobrescreve(self):
        (self.destino_dir / "nota.txt").write_text("outro")
        with self.assertRaises(ErroAcao):
            mover(self.arquivo, self.destino_dir, self.home)
        self.assertTrue(self.arquivo.exists())

    def test_nao_move_a_home(self):
        with self.assertRaises(ErroAcao):
            mover(self.home, self.destino_dir, self.home)

    def test_nao_move_pasta_principal(self):
        (self.home / ".config").mkdir()
        (self.home / "Documentos").mkdir()
        (self.home / ".config" / "user-dirs.dirs").write_text(
            'XDG_DOCUMENTS_DIR="$HOME/Documentos"\n'
        )
        with self.assertRaises(ErroAcao):
            mover(self.home / "Documentos", self.destino_dir, self.home)


class TestLixeira(Base):
    def test_chama_gio_trash_sem_shell(self):
        chamadas = []

        def falso(comando, **kwargs):
            chamadas.append((comando, kwargs))
            return SimpleNamespace(returncode=0)

        lixeira(self.arquivo, self.home, rodar=falso)
        comando, kwargs = chamadas[0]
        self.assertEqual(comando, ["gio", "trash", "--", str(self.arquivo)])
        self.assertNotIn("shell", kwargs)
        self.assertTrue(self.arquivo.exists())  # o falso não apaga nada

    def test_falha_do_gio(self):
        with self.assertRaises(ErroAcao):
            lixeira(
                self.arquivo,
                self.home,
                rodar=lambda *a, **k: SimpleNamespace(returncode=1),
            )

    def test_gio_ausente(self):
        def falso(*a, **k):
            raise FileNotFoundError

        with self.assertRaises(ErroAcao):
            lixeira(self.arquivo, self.home, rodar=falso)

    def test_tempo_esgotado(self):
        def falso(*a, **k):
            raise subprocess.TimeoutExpired("gio", 1)

        with self.assertRaises(ErroAcao):
            lixeira(self.arquivo, self.home, rodar=falso)

    def test_fora_da_home_nem_chama_o_gio(self):
        fora = self.raiz / "fora.txt"
        fora.write_text("x")
        chamadas = []
        with self.assertRaises(ErroAcao):
            lixeira(fora, self.home, rodar=lambda *a, **k: chamadas.append(a))
        self.assertEqual(chamadas, [])



class TestCriar(Base):
    def test_cria_pasta(self):
        nova = criar_pasta("Testes", self.destino_dir, self.home)
        self.assertEqual(nova, self.destino_dir / "Testes")
        self.assertTrue(nova.is_dir())

    def test_cria_arquivo_vazio(self):
        novo = criar_arquivo("ideias.txt", self.destino_dir, self.home)
        self.assertTrue(novo.is_file())
        self.assertEqual(novo.read_text(), "")

    def test_nao_sobrescreve(self):
        with self.assertRaises(ErroAcao):
            criar_arquivo("nota.txt", self.origem_dir, self.home)
        self.assertEqual(self.arquivo.read_text(), "oi")

    def test_pasta_ja_existente(self):
        with self.assertRaises(ErroAcao):
            criar_pasta("A", self.home, self.home)

    def test_nomes_invalidos(self):
        for nome in ("", "  ", ".", "..", "a/b", ".oculto", "x" * 300):
            with self.subTest(nome=nome):
                with self.assertRaises(ErroAcao):
                    criar_pasta(nome, self.destino_dir, self.home)

    def test_fora_da_home(self):
        fora = self.raiz / "fora"
        fora.mkdir()
        with self.assertRaises(ErroAcao):
            criar_pasta("X", fora, self.home)

    def test_pasta_inexistente(self):
        with self.assertRaises(ErroAcao):
            criar_pasta("X", self.home / "naoexiste", self.home)


class TestRenomear(Base):
    def test_renomeia_arquivo(self):
        novo = renomear(self.arquivo, "ideia.txt", self.home)
        self.assertEqual(novo, self.origem_dir / "ideia.txt")
        self.assertFalse(self.arquivo.exists())
        self.assertEqual(novo.read_text(), "oi")

    def test_renomeia_pasta(self):
        novo = renomear(self.destino_dir, "C", self.home)
        self.assertTrue(novo.is_dir())
        self.assertFalse(self.destino_dir.exists())

    def test_nao_sobrescreve(self):
        (self.origem_dir / "outra.txt").write_text("x")
        with self.assertRaises(ErroAcao):
            renomear(self.arquivo, "outra.txt", self.home)
        self.assertTrue(self.arquivo.exists())

    def test_nome_invalido(self):
        with self.assertRaises(ErroAcao):
            renomear(self.arquivo, "a/b.txt", self.home)

    def test_origem_fora_da_home(self):
        fora = self.raiz / "fora.txt"
        fora.write_text("x")
        with self.assertRaises(ErroAcao):
            renomear(fora, "y.txt", self.home)

    def test_pasta_principal_protegida(self):
        with self.assertRaises(ErroAcao):
            renomear(self.home, "outra", self.home)

if __name__ == "__main__":
    unittest.main()
