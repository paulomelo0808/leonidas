import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas.apps.busca import buscar
from leonidas.apps.indice import App, montar_indice
from leonidas.apps.leitura import ler_entrada
from leonidas.despacho import processar

ENTRADA = "[Desktop Entry]\nType=Application\nName=Zed\nGenericName=Editor\n"


def _criar(pasta: str, nome: str, conteudo: str) -> Path:
    caminho = Path(pasta) / nome
    caminho.write_text(conteudo, encoding="utf-8")
    return caminho


def _app(nome: str, *termos: str) -> App:
    return App(nome.lower(), nome, Path("/x.desktop"), termos)


INDICE = [
    _app("Zed", "zed", "editor"),
    _app("Google Chrome", "google chrome", "chrome"),
    _app("Chromium", "chromium"),
    _app("Terminal", "terminal"),
]


class TestLeitura(unittest.TestCase):
    def test_le_chaves_da_secao(self):
        with tempfile.TemporaryDirectory() as pasta:
            dados = ler_entrada(_criar(pasta, "zed.desktop", ENTRADA))
        self.assertEqual(dados["Name"], "Zed")
        self.assertEqual(dados["GenericName"], "Editor")


class TestIndice(unittest.TestCase):
    def test_ignora_ocultos_e_nao_aplicativos(self):
        oculto = ENTRADA.replace("Name=Zed", "Name=Oculto") + "NoDisplay=true\n"
        link = "[Desktop Entry]\nType=Link\nName=Link\n"
        with tempfile.TemporaryDirectory() as pasta:
            _criar(pasta, "zed.desktop", ENTRADA)
            _criar(pasta, "oculto.desktop", oculto)
            _criar(pasta, "link.desktop", link)
            apps = montar_indice((Path(pasta),))
        self.assertEqual([a.nome for a in apps], ["Zed"])

    def test_primeira_pasta_tem_prioridade(self):
        outro = ENTRADA.replace("Name=Zed", "Name=Outro")
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            _criar(a, "zed.desktop", ENTRADA)
            _criar(b, "zed.desktop", outro)
            apps = montar_indice((Path(a), Path(b)))
        self.assertEqual(apps[0].nome, "Zed")

        def test_inclui_nome_em_portugues(self):
            com_pt = ENTRADA + "Name[pt_BR]=Arquivos\n"
            with tempfile.TemporaryDirectory() as pasta:
                _criar(pasta, "zed.desktop", com_pt)
                apps = montar_indice((Path(pasta),))
            self.assertIn("arquivos", apps[0].termos)

    def test_guarda_wm_class(self):
        com_classe = ENTRADA + "StartupWMClass=dev.zed.Zed\n"
        with tempfile.TemporaryDirectory() as pasta:
            _criar(pasta, "zed.desktop", com_classe)
            apps = montar_indice((Path(pasta),))
        self.assertEqual(apps[0].wm_class, "dev.zed.Zed")


class TestBusca(unittest.TestCase):
    def test_nome_exato(self):
        self.assertEqual(buscar("Zed", INDICE).nome, "Zed")

    def test_palavra_do_nome(self):
        self.assertEqual(buscar("chrome", INDICE).nome, "Google Chrome")

    def test_erro_de_grafia_do_whisper(self):
        self.assertEqual(buscar("zede", INDICE).nome, "Zed")

    def test_sem_correspondencia(self):
        self.assertIsNone(buscar("calculadora", INDICE))
        self.assertIsNone(buscar("", INDICE))


class TestSkillAbrirApp(unittest.TestCase):
    def setUp(self):
        padroes = (
            patch("leonidas.skills.apps.obter_indice", return_value=INDICE),
            patch("leonidas.skills.apps.lancar", return_value=True),
        )
        self.indice, self.lancar = (p.start() for p in padroes)
        for p in padroes:
            self.addCleanup(p.stop)

    def test_abre_app_encontrado(self):
        self.assertEqual(processar("Abre o Zed"), "Abrindo Zed.")
        self.lancar.assert_called_once_with(INDICE[0])

    def test_app_inexistente(self):
        self.assertIn("Não encontrei", processar("abre a calculadora"))
        self.lancar.assert_not_called()

    def test_falha_ao_lancar(self):
        self.lancar.return_value = False
        self.assertEqual(processar("abre o zed"), "Não consegui abrir Zed.")


if __name__ == "__main__":
    unittest.main()