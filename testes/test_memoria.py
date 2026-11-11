import tempfile
import unittest
from pathlib import Path

from leonidas.memoria import busca, estado

FRONT = "---\ntipo: estado\n---\n\n"


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)

    def nota(self, rel: str, texto: str):
        caminho = self.raiz / rel
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(texto, encoding="utf-8")


class EstadoTeste(Base):
    def projeto(self, nome="Reabilita360"):
        base = f"10-Projetos/{nome}"
        self.nota(f"{base}/Estado Atual.md", FRONT + "# Estado Atual\n\nBanco SQLite pronto.\n")
        self.nota(f"{base}/Próximos Passos.md", FRONT + "# Próximos Passos\n\n- [ ] Sincronização offline\n")

    def test_le_estado_e_proximos_passos(self):
        self.projeto()
        saida = estado.texto("reabilita360", self.raiz)
        self.assertIn("Banco SQLite pronto.", saida)
        self.assertIn("Sincronização offline", saida)
        self.assertNotIn("tipo: estado", saida)
        self.assertNotIn("# Estado Atual", saida)

    def test_nome_falado_com_espaco(self):
        self.projeto()
        self.assertIn("Banco SQLite", estado.texto("Reabilita 360", self.raiz))

    def test_projeto_inexistente_lista_os_conhecidos(self):
        self.projeto()
        saida = estado.texto("Photoshop", self.raiz)
        self.assertIn("Não achei o projeto Photoshop", saida)
        self.assertIn("Reabilita360", saida)

    def test_nota_so_com_titulo_esta_vazia(self):
        self.nota("10-Projetos/BIOVOX/Estado Atual.md", FRONT + "# Estado Atual\n")
        self.assertIn("ainda vazio", estado.texto("biovox", self.raiz))

    def test_nota_longa_e_cortada(self):
        self.nota("10-Projetos/Leonidas/Estado Atual.md", FRONT + "# Estado Atual\n\n" + "a" * 5000)
        saida = estado.texto("leonidas", self.raiz)
        self.assertLess(len(saida), 1500)
        self.assertIn("…", saida)

    def test_nao_sai_do_vault(self):
        self.projeto()
        self.assertIn("Não achei", estado.texto("../..", self.raiz))

    def test_vault_ausente(self):
        saida = estado.texto("", self.raiz / "nao_existe")
        self.assertEqual(saida, "O cérebro ainda não tem projetos.")


class BuscaTeste(Base):
    def test_acha_o_trecho_certo_e_mostra_a_nota(self):
        self.nota(
            "10-Projetos/Leonidas/Decisões.md",
            FRONT + "## Voz\n- Whisper medium em CPU.\n\n## Memória\n- O vault é a única memória.\n",
        )
        saida = busca.texto("qual whisper usamos?", self.raiz)
        self.assertIn("10-Projetos/Leonidas/Decisões", saida)
        self.assertIn("Whisper medium", saida)
        self.assertNotIn("única memória", saida)

    def test_ignora_acentos(self):
        self.nota("A.md", "Autenticação com JWT.\n")
        self.assertIn("JWT", busca.texto("autenticacao", self.raiz))

    def test_ignora_pastas_ocultas(self):
        self.nota(".obsidian/x.md", "segredo\n")
        self.assertIn("Não achei nada", busca.texto("segredo", self.raiz))

    def test_frontmatter_nao_entra_na_busca(self):
        self.nota("A.md", "---\ntipo: zebra\n---\n\ntexto qualquer\n")
        self.assertIn("Não achei nada", busca.texto("zebra", self.raiz))

    def test_mais_termos_vem_primeiro(self):
        self.nota("A.md", "banco sqlite local\n")
        self.nota("B.md", "banco de dados\n")
        saida = busca.texto("banco sqlite", self.raiz)
        self.assertLess(saida.index("- A:"), saida.index("- B:"))

    def test_so_palavras_de_parada(self):
        self.assertEqual(busca.texto("o que é", self.raiz), "Diga o que devo procurar no cérebro.")

    def test_limita_o_numero_de_trechos(self):
        for i in range(8):
            self.nota(f"n{i}.md", "banco de dados\n")
        saida = busca.texto("banco", self.raiz)
        self.assertEqual(saida.count("\n- "), busca.MAX_TRECHOS)


if __name__ == "__main__":
    unittest.main()
