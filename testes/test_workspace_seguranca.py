"""A página guarda o token do Leo: nenhum script de terceiros pode vir de fábrica."""
import json
import re
import unittest
from pathlib import Path

from leonidas import configuracao

PASTA = Path(__file__).resolve().parent.parent / "workspace"


def politica() -> dict[str, list[str]]:
    dados = json.loads((PASTA / "vercel.json").read_text(encoding="utf-8"))
    cabecalhos = {c["key"]: c["value"] for c in dados["headers"][0]["headers"]}
    partes = (p.split() for p in cabecalhos["Content-Security-Policy"].split(";"))
    return {p[0]: p[1:] for p in partes if p}


class TestPagina(unittest.TestCase):
    def test_so_tem_scripts_proprios(self):
        html = (PASTA / "index.html").read_text(encoding="utf-8")
        fontes = re.findall(r'<script[^>]*\bsrc="([^"]+)"', html)
        self.assertTrue(fontes)
        for fonte in fontes:
            self.assertNotIn("//", fonte)
            self.assertTrue((PASTA / fonte).is_file(), fonte)
        self.assertNotRegex(html, r"<script(?![^>]*\bsrc=)")

    def test_politica_bloqueia_outros_scripts(self):
        self.assertEqual(
            politica()["script-src"],
            ["'self'", "https://accounts.google.com/gsi/client"],
        )

    def test_politica_permite_a_porta_do_leo(self):
        porta = configuracao.atual().valor("interface.porta")
        self.assertIn(f"ws://127.0.0.1:{porta}", politica()["connect-src"])
        self.assertIn(f"ws://127.0.0.1:{porta}", (PASTA / "leo.js").read_text("utf-8"))


if __name__ == "__main__":
    unittest.main()
