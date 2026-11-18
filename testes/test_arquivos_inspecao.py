import tempfile
import unittest
from pathlib import Path

from leonidas.arquivos.inspecao import Resumo, inspecionar


class TestInspecionar(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.pasta = self.raiz / "Projeto"
        (self.pasta / "sub").mkdir(parents=True)
        (self.pasta / "a.txt").write_text("alfa")  # 4 bytes
        (self.pasta / "sub" / "b.txt").write_text("beta")  # 4 bytes
        (self.pasta / ".oculto").write_text("xx")  # 2 bytes: conta no tamanho, não na lista

    def test_soma_tudo_e_conta_o_primeiro_nivel(self):
        self.assertEqual(inspecionar(self.pasta), Resumo(10, 1, 1, False))

    def test_link_aparece_na_lista_mas_nao_no_tamanho(self):
        fora = self.raiz / "fora.txt"
        fora.write_bytes(b"x" * 100)
        (self.pasta / "link.txt").symlink_to(fora)
        resumo = inspecionar(self.pasta)
        self.assertEqual(resumo.tamanho, 10)
        self.assertEqual(resumo.arquivos, 2)

    def test_arquivo(self):
        self.assertEqual(inspecionar(self.pasta / "a.txt"), Resumo(4, 0, 0, False))

    def test_pasta_vazia(self):
        (self.raiz / "Vazia").mkdir()
        self.assertEqual(inspecionar(self.raiz / "Vazia"), Resumo(0, 0, 0, False))

    def test_inexistente(self):
        self.assertEqual(inspecionar(self.raiz / "nada"), Resumo(0, 0, 0, False))

    def test_limite_corta_a_soma(self):
        self.assertTrue(inspecionar(self.pasta, limite=1).incompleto)
