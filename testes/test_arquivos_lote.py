import tempfile
import unittest
from pathlib import Path

from leonidas.arquivos import acoes, lote
from leonidas.arquivos.acoes import ErroAcao, ErroConflito


class TestCategoria(unittest.TestCase):
    def test_apelidos(self):
        casos = {
            "pdfs": "PDF", "PDF": "PDF", "Imagens": "imagem", "fotos": "imagem",
            "vídeos": "vídeo", "músicas": "música", "áudios": "música",
            "zips": "arquivo compactado", "planilhas": "planilha",
            "apresentações": "apresentação", "textos": "texto",
        }
        for falado, singular in casos.items():
            with self.subTest(falado=falado):
                self.assertEqual(lote.categoria(falado).singular, singular)

    def test_desconhecida(self):
        self.assertIsNone(lote.categoria("arquivos"))
        self.assertIsNone(lote.categoria("documentos"))

    def test_nomes_falados(self):
        self.assertEqual(
            lote.nomes_falados(),
            "PDFs, imagens, vídeos, músicas, arquivos compactados, planilhas, apresentações e textos",
        )


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.pasta = self.home / "Downloads"
        self.destino = self.home / "Documentos"
        (self.pasta / "sub").mkdir(parents=True)
        self.destino.mkdir()
        for nome in ("a.pdf", "B.PDF", "c.txt", ".oculto.pdf"):
            (self.pasta / nome).write_text("x")
        (self.pasta / "sub" / "d.pdf").write_text("x")
        (self.pasta / "pasta.pdf").mkdir()
        fora = self.home / "fora.pdf"
        fora.write_text("x")
        (self.pasta / "link.pdf").symlink_to(fora)
        self.pdf = lote.categoria("pdfs")


class TestEncontrar(Base):
    def test_so_arquivos_do_primeiro_nivel(self):
        nomes = [c.name for c in lote.encontrar(self.pasta, self.pdf)]
        self.assertEqual(nomes, ["a.pdf", "B.PDF"])

    def test_pasta_inexistente(self):
        self.assertEqual(lote.encontrar(self.home / "nada", self.pdf), [])


class TestExecutar(Base):
    def test_mover_pula_o_que_ja_existe_no_destino(self):
        (self.destino / "a.pdf").write_text("antigo")
        itens = lote.encontrar(self.pasta, self.pdf)
        resultado = lote.executar(acoes.mover, itens, self.destino, self.home)
        self.assertEqual(resultado, lote.Resultado(1, 1, 0))
        self.assertTrue((self.destino / "B.PDF").exists())
        self.assertFalse((self.pasta / "B.PDF").exists())
        self.assertTrue((self.pasta / "a.pdf").exists())  # o que conflitou ficou
        self.assertEqual((self.destino / "a.pdf").read_text(), "antigo")

    def test_copiar_mantem_os_originais(self):
        itens = lote.encontrar(self.pasta, self.pdf)
        resultado = lote.executar(acoes.copiar, itens, self.destino, self.home)
        self.assertEqual(resultado, lote.Resultado(2, 0, 0))
        for nome in ("a.pdf", "B.PDF"):
            self.assertTrue((self.pasta / nome).exists())
            self.assertTrue((self.destino / nome).exists())

    def test_o_que_falha_nao_derruba_os_outros(self):
        itens = lote.encontrar(self.pasta, self.pdf)
        (self.pasta / "a.pdf").unlink()  # sumiu entre a pergunta e o sim
        resultado = lote.executar(acoes.mover, itens, self.destino, self.home)
        self.assertEqual(resultado, lote.Resultado(1, 0, 1))

    def test_conflito_e_um_erro_de_acao(self):
        (self.destino / "a.pdf").write_text("antigo")
        with self.assertRaises(ErroConflito) as ctx:
            acoes.copiar(self.pasta / "a.pdf", self.destino, self.home)
        self.assertIsInstance(ctx.exception, ErroAcao)