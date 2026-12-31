import json
import unittest
from pathlib import Path

from leonidas.interface import comandos

ARQUIVO = Path(__file__).resolve().parent.parent / "workspace" / "sugestoes.js"


class TestSugestoes(unittest.TestCase):
    def test_o_site_aceita_todas_as_sugestoes(self):
        texto = ARQUIVO.read_text(encoding="utf-8")
        grupos = json.loads(texto[texto.index("{"):texto.rindex("}") + 1])
        for frase in (f for grupo in grupos.values() for f in grupo):
            with self.subTest(frase=frase):
                self.assertIsNotNone(comandos.preparar(frase))


if __name__ == "__main__":
    unittest.main()
