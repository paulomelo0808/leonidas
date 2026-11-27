import tempfile
import unittest
from pathlib import Path

from leonidas.configuracao import segredos


class TestSegredos(unittest.TestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        self.arquivo = self.pasta / "segredos.toml"

    def _escrever(self, texto):
        self.arquivo.write_text(texto, encoding="utf-8")
        self.arquivo.chmod(0o600)

    def test_le_do_arquivo(self):
        self._escrever('ntfy_topico = "leo-abc"\n')
        self.assertEqual(segredos.obter("ntfy_topico", self.arquivo, {}), "leo-abc")

    def test_ambiente_vence_o_arquivo(self):
        self._escrever('ntfy_topico = "do-arquivo"\n')
        ambiente = {"LEONIDAS_SEGREDO_NTFY_TOPICO": "do-ambiente"}
        self.assertEqual(segredos.obter("ntfy_topico", self.arquivo, ambiente), "do-ambiente")

    def test_arquivo_faltando_devolve_none(self):
        self.assertIsNone(segredos.obter("ntfy_topico", self.pasta / "nao_existe.toml", {}))

    def test_arquivo_quebrado_devolve_none(self):
        self._escrever("isto não é toml ===")
        self.assertIsNone(segredos.obter("ntfy_topico", self.arquivo, {}))

    def test_valor_vazio_ou_nao_texto_devolve_none(self):
        self._escrever('a = ""\nb = 5\n')
        self.assertIsNone(segredos.obter("a", self.arquivo, {}))
        self.assertIsNone(segredos.obter("b", self.arquivo, {}))


if __name__ == "__main__":
    unittest.main()