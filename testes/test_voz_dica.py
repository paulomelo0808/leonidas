import tempfile
import unittest
from pathlib import Path

from leonidas.apps.indice import criar_app
from leonidas.voz.dica import VERBOS, montar_dica


class TestMontarDica(unittest.TestCase):
    def test_verbos_e_apps_curtos_primeiro(self):
        self.assertEqual(montar_dica(["Spotify", "Zed"]), f"{VERBOS}: Zed, Spotify.")

    def test_sem_apps_so_os_verbos(self):
        self.assertEqual(montar_dica([]), f"{VERBOS}.")

    def test_tira_parenteses(self):
        self.assertEqual(montar_dica(["ImageMagick (color depth=q16)"]), f"{VERBOS}: ImageMagick.")

    def test_tira_prefixo_de_marca(self):
        self.assertEqual(montar_dica(["Google Chrome"]), f"{VERBOS}: Chrome.")

    def test_descarta_repetidos_sem_olhar_a_caixa(self):
        self.assertEqual(montar_dica(["Zed", "zed"]), f"{VERBOS}: Zed.")

    def test_descarta_nomes_longos(self):
        self.assertEqual(montar_dica(["Atualizar Banco Reabilita360"]), f"{VERBOS}.")

    def test_respeita_o_limite(self):
        dica = montar_dica(["Cc", "Aaaaaaaa", "Bbbbbbbbbbbb"], limite=len(VERBOS) + 20)
        self.assertEqual(dica, f"{VERBOS}: Cc, Aaaaaaaa.")

    def test_inclui_os_verbos_de_arquivos_e_pastas(self):
        for palavra in ("copie", "mova", "exclua", "apague", "pasta", "arquivo"):
            self.assertIn(palavra, VERBOS)

    def test_nunca_passa_do_limite_mesmo_com_muitos_apps(self):
        nomes = [f"Programa{i:02d}" for i in range(80)]
        self.assertLessEqual(len(montar_dica(nomes)), 500)


class TestNomeFalado(unittest.TestCase):
    def _app(self, extra=""):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "teste.desktop"
            caminho.write_text(
                "[Desktop Entry]\nType=Application\nName=Calculator\n" + extra + "Exec=teste\n",
                encoding="utf-8",
            )
            return criar_app(caminho)

    def test_usa_o_nome_em_portugues(self):
        self.assertEqual(self._app("Name[pt_BR]=Calculadora\n").nome_falado, "Calculadora")

    def test_sem_traducao_usa_o_nome_padrao(self):
        self.assertEqual(self._app().nome_falado, "Calculator")