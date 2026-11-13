import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.arquivos import navegacao
from leonidas.skills import arquivos as base


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.pasta = self.home / "Projeto"
        self.pasta.mkdir(parents=True)
        (self.pasta / "a.txt").write_text("alfa")
        (self.home / "nota.txt").write_text("oi")
        for troca in (
            mock.patch.object(base, "_home", return_value=self.home),
            mock.patch.object(base, "_navegacao", navegacao.Navegacao()),
        ):
            troca.start()
            self.addCleanup(troca.stop)

    def dizer(self, texto):
        return despacho.processar(texto)


class TestCompactar(Base):
    def test_compacta_pasta(self):
        resposta = self.dizer("Compacte a pasta Projeto")
        self.assertTrue((self.home / "Projeto.zip").is_file())
        self.assertIn("Projeto.zip", resposta)

    def test_compacta_arquivo(self):
        self.dizer("Compacte o arquivo nota")
        self.assertTrue((self.home / "nota.zip").is_file())

    def test_nao_sobrescreve(self):
        (self.home / "Projeto.zip").write_bytes(b"antigo")
        resposta = self.dizer("Compacte a pasta Projeto")
        self.assertIn("Já existe", resposta)
        self.assertEqual((self.home / "Projeto.zip").read_bytes(), b"antigo")

    def test_nao_encontrou(self):
        self.assertIn("Não encontrei", self.dizer("Compacte a pasta Fantasma"))


class TestExtrair(Base):
    def setUp(self):
        super().setUp()
        with zipfile.ZipFile(self.home / "pacote.zip", "w") as zip_:
            zip_.writestr("a.txt", "1")

    def test_extrai(self):
        resposta = self.dizer("Extraia o arquivo pacote")
        self.assertEqual((self.home / "pacote" / "a.txt").read_text(), "1")
        self.assertIn("pacote", resposta)

    def test_pasta_ja_existe(self):
        (self.home / "pacote").mkdir()
        self.assertIn("Já existe", self.dizer("Extraia o arquivo pacote"))
