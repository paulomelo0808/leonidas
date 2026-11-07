import tempfile
import unittest
from pathlib import Path

from leonidas.arquivos.alvo import resolver_arquivo, resolver_pasta


class TestAlvo(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.home = self.raiz / "home"
        self.home.mkdir()

    def _arquivo(self, relativo):
        caminho = self.home / relativo
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text("x")
        return caminho

    def test_arquivo_sem_extensao_falada(self):
        achado = self._arquivo("Documentos/relatorio-final.pdf")
        self.assertEqual(resolver_arquivo("relatório final", self.home), (achado,))

    def test_arquivo_com_extensao_falada(self):
        achado = self._arquivo("Documentos/relatorio.pdf")
        self.assertEqual(resolver_arquivo("relatorio pdf", self.home), (achado,))

    def test_underscore_vale_como_espaco(self):
        achado = self._arquivo("nota_fiscal.txt")
        self.assertEqual(resolver_arquivo("nota fiscal", self.home), (achado,))

    def test_nome_parcial_nao_casa(self):
        self._arquivo("relatorio-final.pdf")
        self.assertEqual(resolver_arquivo("relatorio", self.home), ())

    def test_ambiguo_devolve_todos(self):
        a = self._arquivo("A/relatorio.pdf")
        b = self._arquivo("B/relatorio.pdf")
        self.assertEqual(resolver_arquivo("relatorio", self.home), (a, b))

    def test_arquivo_nao_acha_pasta_de_mesmo_nome(self):
        (self.home / "projeto").mkdir()
        self.assertEqual(resolver_arquivo("projeto", self.home), ())

    def test_pasta_conhecida(self):
        (self.home / ".config").mkdir()
        (self.home / "Downloads").mkdir()
        (self.home / ".config" / "user-dirs.dirs").write_text(
            'XDG_DOWNLOAD_DIR="$HOME/Downloads"\n'
        )
        self.assertEqual(
            resolver_pasta("downloads", self.home), (self.home / "Downloads",)
        )

    def test_pasta_por_nome_exato(self):
        (self.home / "Trabalho" / "reabilita").mkdir(parents=True)
        self.assertEqual(
            resolver_pasta("reabilita", self.home),
            (self.home / "Trabalho" / "reabilita",),
        )

    def test_pasta_nao_acha_arquivo(self):
        self._arquivo("projeto")
        self.assertEqual(resolver_pasta("projeto", self.home), ())

    def test_ignora_ocultos(self):
        self._arquivo(".segredo/relatorio.pdf")
        self.assertEqual(resolver_arquivo("relatorio", self.home), ())

    def test_ignora_symlink_para_fora(self):
        fora = self.raiz / "fora"
        fora.mkdir()
        (fora / "relatorio.pdf").write_text("x")
        (self.home / "atalho").symlink_to(fora)
        self.assertEqual(resolver_arquivo("relatorio", self.home), ())

    def test_respeita_a_profundidade(self):
        self._arquivo("a/b/c/d/relatorio.pdf")
        self.assertEqual(resolver_arquivo("relatorio", self.home), ())

    def test_palavras_juntas_como_o_whisper_junta(self):
        achado = self._arquivo("leo_copia.txt")
        self.assertEqual(resolver_arquivo("leocopia", self.home), (achado,))

    def test_palavras_separadas_como_o_whisper_separa(self):
        pasta = self.home / "Reabilita360"
        pasta.mkdir()
        self.assertEqual(resolver_pasta("reabilita 360", self.home), (pasta,))

    def test_pessoal_e_a_home(self):
        self.assertEqual(resolver_pasta("pessoal", self.home), (self.home,))
        self.assertEqual(resolver_pasta("pasta pessoal", self.home), (self.home,))

    def test_juntar_nao_vira_nome_parcial(self):
        self._arquivo("relatorio-final.pdf")
        self.assertEqual(resolver_arquivo("relatorio", self.home), ())

    def test_vazio_nao_acha_nada(self):
        self._arquivo("relatorio.pdf")
        self.assertEqual(resolver_arquivo("  ", self.home), ())


if __name__ == "__main__":
    unittest.main()