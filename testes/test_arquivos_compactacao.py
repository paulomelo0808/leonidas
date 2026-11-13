import io
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.compactacao import compactar, extrair, tamanho


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name).resolve()
        self.home = self.raiz / "home"
        self.home.mkdir()
        self.pasta = self.home / "Projeto"
        (self.pasta / "sub").mkdir(parents=True)
        (self.pasta / "a.txt").write_text("alfa")
        (self.pasta / "sub" / "b.txt").write_text("beta")
        self.arquivo = self.home / "nota.txt"
        self.arquivo.write_text("oi")

    def criar_zip(self, caminho, conteudo):
        with zipfile.ZipFile(caminho, "w", zipfile.ZIP_DEFLATED) as zip_:
            for nome, texto in conteudo.items():
                zip_.writestr(nome, texto)

    def criar_tar(self, caminho, conteudo):
        with tarfile.open(caminho, "w:gz") as tar_:
            for nome, dados in conteudo.items():
                info = tarfile.TarInfo(nome)
                info.size = len(dados)
                tar_.addfile(info, io.BytesIO(dados))

    def sobras(self):
        return list(self.home.glob(".leo-extrair-*")) + list(self.home.glob("*.parcial"))


class TestTamanho(Base):
    def test_soma_a_pasta(self):
        self.assertEqual(tamanho(self.pasta), 8)

    def test_arquivo(self):
        self.assertEqual(tamanho(self.arquivo), 2)

    def test_link_nao_conta(self):
        (self.pasta / "link.txt").symlink_to(self.arquivo)
        self.assertEqual(tamanho(self.pasta), 8)


class TestCompactar(Base):
    def test_compacta_pasta_guardando_a_estrutura(self):
        destino = compactar(self.pasta, self.home)
        self.assertEqual(destino, self.home / "Projeto.zip")
        with zipfile.ZipFile(destino) as zip_:
            nomes = set(zip_.namelist())
        self.assertTrue({"Projeto/a.txt", "Projeto/sub/b.txt"} <= nomes)
        self.assertTrue(self.pasta.exists())
        self.assertEqual(self.sobras(), [])

    def test_compacta_arquivo_com_nome_sem_extensao(self):
        destino = compactar(self.arquivo, self.home)
        self.assertEqual(destino.name, "nota.zip")
        with zipfile.ZipFile(destino) as zip_:
            self.assertEqual(zip_.namelist(), ["nota.txt"])

    def test_nao_sobrescreve(self):
        existente = self.home / "Projeto.zip"
        existente.write_bytes(b"antigo")
        with self.assertRaises(ErroAcao):
            compactar(self.pasta, self.home)
        self.assertEqual(existente.read_bytes(), b"antigo")

    def test_links_ficam_de_fora(self):
        segredo = self.raiz / "segredo.txt"
        segredo.write_text("x")
        (self.pasta / "link.txt").symlink_to(segredo)
        with zipfile.ZipFile(compactar(self.pasta, self.home)) as zip_:
            self.assertFalse(any("link" in n for n in zip_.namelist()))

    def test_acima_do_limite(self):
        with self.assertRaises(ErroAcao) as ctx:
            compactar(self.pasta, self.home, limite=4)
        self.assertIn("grande demais", str(ctx.exception))
        self.assertFalse((self.home / "Projeto.zip").exists())

    def test_fora_da_home(self):
        fora = self.raiz / "fora.txt"
        fora.write_text("x")
        with self.assertRaises(ErroAcao):
            compactar(fora, self.home)

    def test_inexistente(self):
        with self.assertRaises(ErroAcao):
            compactar(self.home / "nao_existe", self.home)


class TestExtrair(Base):
    def test_extrai_zip_para_pasta_nova(self):
        self.criar_zip(self.home / "pacote.zip", {"x/a.txt": "1", "b.txt": "2"})
        destino = extrair(self.home / "pacote.zip", self.home)
        self.assertEqual(destino, self.home / "pacote")
        self.assertEqual((destino / "x" / "a.txt").read_text(), "1")
        self.assertEqual((destino / "b.txt").read_text(), "2")
        self.assertEqual(self.sobras(), [])

    def test_extrai_tar_gz(self):
        self.criar_tar(self.home / "dados.tar.gz", {"x/a.txt": b"1"})
        destino = extrair(self.home / "dados.tar.gz", self.home)
        self.assertEqual(destino.name, "dados")
        self.assertEqual((destino / "x" / "a.txt").read_text(), "1")

    def test_ida_e_volta(self):
        zip_ = compactar(self.pasta, self.home)
        zip_.rename(self.home / "copia.zip")
        destino = extrair(self.home / "copia.zip", self.home)
        self.assertEqual((destino / "Projeto" / "sub" / "b.txt").read_text(), "beta")

    def test_pasta_de_destino_ja_existe(self):
        self.criar_zip(self.home / "pacote.zip", {"a.txt": "1"})
        (self.home / "pacote").mkdir()
        with self.assertRaises(ErroAcao):
            extrair(self.home / "pacote.zip", self.home)
        self.assertEqual(list((self.home / "pacote").iterdir()), [])
        self.assertEqual(self.sobras(), [])

    def test_zip_nao_escapa_da_pasta(self):
        self.criar_zip(self.home / "pacote.zip", {"../fora.txt": "x"})
        destino = extrair(self.home / "pacote.zip", self.home)
        self.assertFalse((self.home / "fora.txt").exists())
        self.assertTrue((destino / "fora.txt").exists())

    def test_tar_com_caminho_fora_e_barrado(self):
        self.criar_tar(self.home / "mau.tar.gz", {"../fora.txt": b"x"})
        with self.assertRaises(ErroAcao):
            extrair(self.home / "mau.tar.gz", self.home)
        self.assertFalse((self.home / "fora.txt").exists())
        self.assertFalse((self.home / "mau").exists())
        self.assertEqual(self.sobras(), [])

    def test_formato_desconhecido(self):
        (self.home / "x.rar").write_bytes(b"x")
        with self.assertRaises(ErroAcao):
            extrair(self.home / "x.rar", self.home)

    def test_pasta_nao_e_arquivo_compactado(self):
        with self.assertRaises(ErroAcao):
            extrair(self.pasta, self.home)

    def test_zip_corrompido(self):
        (self.home / "ruim.zip").write_bytes(b"isto nao e um zip")
        with self.assertRaises(ErroAcao):
            extrair(self.home / "ruim.zip", self.home)
        self.assertEqual(self.sobras(), [])

    def test_arquivo_compactado_grande_demais(self):
        self.criar_zip(self.home / "pacote.zip", {"a.txt": "x" * 100})
        with self.assertRaises(ErroAcao) as ctx:
            extrair(self.home / "pacote.zip", self.home, limite=10)
        self.assertIn("grande demais", str(ctx.exception))

    def test_ocuparia_demais_depois_de_extraido(self):
        self.criar_zip(self.home / "bomba.zip", {"zeros.bin": "0" * 10000})
        with self.assertRaises(ErroAcao) as ctx:
            extrair(self.home / "bomba.zip", self.home, limite=1000)
        self.assertIn("depois de extraído", str(ctx.exception))
        self.assertFalse((self.home / "bomba").exists())
        self.assertEqual(self.sobras(), [])

    def test_fora_da_home(self):
        fora = self.raiz / "fora.zip"
        self.criar_zip(fora, {"a.txt": "1"})
        with self.assertRaises(ErroAcao):
            extrair(fora, self.home)