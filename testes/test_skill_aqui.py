import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.apps.indice import App
from leonidas.arquivos import area, navegacao
from leonidas.arquivos.acoes import ErroAcao
from leonidas.router import interpretar
from leonidas.skills import apps as programas
from leonidas.skills import arquivos as base
from leonidas.skills import arquivos_abrir_com as com_programa
from leonidas.skills import arquivos_aqui as modulo

DADOS = {
    "zed.desktop": {"Exec": "zed %U", "Categories": "Utility;TextEditor;"},
    "terminal.desktop": {"Exec": "gnome-terminal", "Categories": "GNOME;System;TerminalEmulator;"},
    "xterm.desktop": {"Exec": "xterm", "Categories": "System;TerminalEmulator;"},
}


def _app(nome):
    return App(nome, nome.capitalize(), Path(f"/usr/share/applications/{nome}.desktop"), (nome,))


def _ler(caminho):
    return DADOS[Path(caminho).name]


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.docs = self.home / "Documentos"
        self.fotos = self.home / "Fotos"
        self.docs.mkdir(parents=True)
        self.fotos.mkdir()
        (self.docs / "relatorio.txt").write_text("rel")
        self.achado = _app("zed")
        self.lancar = mock.Mock(return_value=True)
        self.terminal = mock.Mock(return_value=True)
        self.copiar = mock.Mock()
        for troca in (
            mock.patch.object(base, "_home", return_value=self.home),
            mock.patch.object(base, "_navegacao", navegacao.Navegacao()),
            mock.patch.object(programas, "_encontrar", side_effect=lambda nome: self.achado),
            mock.patch.object(com_programa, "lancar", self.lancar),
            mock.patch.object(com_programa, "ler_entrada", _ler),
            mock.patch.object(modulo, "ler_entrada", _ler),
            mock.patch.object(modulo, "lancar_terminal", self.terminal),
            mock.patch.object(area, "copiar_texto", self.copiar),
        ):
            troca.start()
            self.addCleanup(troca.stop)

    def dizer(self, texto):
        return despacho.processar(texto)


class TestAbrirAqui(Base):
    def test_programa_na_pasta_atual(self):
        base._navegacao.lembrar(self.docs)
        resposta = self.dizer("Abra o Zed aqui")
        self.lancar.assert_called_once_with(self.achado, (self.docs,))
        self.assertIn("Documentos", resposta)

    def test_sem_pasta_atual(self):
        self.assertIn("Abra uma pasta primeiro", self.dizer("Abra o Zed aqui"))
        self.lancar.assert_not_called()

    def test_terminal_do_gnome_abre_dentro_da_pasta(self):
        self.achado = _app("terminal")
        base._navegacao.lembrar(self.docs)
        resposta = self.dizer("Abra o terminal aqui")
        self.terminal.assert_called_once_with(self.docs)
        self.lancar.assert_not_called()
        self.assertIn("Documentos", resposta)

    def test_outro_terminal_nao_e_suportado(self):
        self.achado = _app("xterm")
        base._navegacao.lembrar(self.docs)
        self.assertIn("terminal do GNOME", self.dizer("Abra o xterm aqui"))
        self.terminal.assert_not_called()

    def test_programa_inexistente(self):
        self.achado = None
        base._navegacao.lembrar(self.docs)
        self.assertIn("Não encontrei um programa", self.dizer("Abra o Fantasma aqui"))

    def test_falha_ao_abrir_o_terminal(self):
        self.achado = _app("terminal")
        self.terminal.return_value = False
        base._navegacao.lembrar(self.docs)
        self.assertIn("Não consegui", self.dizer("Abra o terminal aqui"))


class TestCopiarCaminho(Base):
    def test_da_pasta_atual(self):
        base._navegacao.lembrar(self.docs)
        for frase in ("Copie o caminho", "Copie o caminho da pasta atual", "Copie o caminho aqui"):
            with self.subTest(frase=frase):
                self.copiar.reset_mock()
                resposta = self.dizer(frase)
                self.copiar.assert_called_once_with(str(self.docs))
                self.assertIn("Documentos", resposta)

    def test_sem_pasta_atual(self):
        self.assertIn("Abra uma pasta primeiro", self.dizer("Copie o caminho"))
        self.copiar.assert_not_called()

    def test_de_um_arquivo(self):
        self.dizer("Copie o caminho do arquivo relatório")
        self.copiar.assert_called_once_with(str(self.docs / "relatorio.txt"))

    def test_de_uma_pasta(self):
        self.dizer("Copie o caminho da pasta Fotos")
        self.copiar.assert_called_once_with(str(self.fotos))

    def test_sem_ferramenta_de_copia(self):
        self.copiar.side_effect = ErroAcao("Falta instalar o xclip.")
        base._navegacao.lembrar(self.docs)
        self.assertIn("xclip", self.dizer("Copie o caminho"))

    def test_item_inexistente(self):
        self.assertIn("Não encontrei", self.dizer("Copie o caminho do arquivo fantasma"))
        self.copiar.assert_not_called()


class TestRegras(unittest.TestCase):
    def test_copiar_caminho(self):
        casos = {
            "Copie o caminho": ("copiar_caminho_atual", {}),
            "Copie o caminho da pasta atual": ("copiar_caminho_atual", {}),
            "Copia o caminho aqui.": ("copiar_caminho_atual", {}),
            "Copie o caminho do arquivo relatório": (
                "copiar_caminho", {"tipo": "arquivo", "nome": "relatorio"}),
            "Copie o caminho da pasta Fotos": (
                "copiar_caminho", {"tipo": "pasta", "nome": "fotos"}),
        }
        for texto, (skill, argumentos) in casos.items():
            with self.subTest(texto=texto):
                achou = interpretar(texto)
                self.assertEqual((achou.skill, achou.argumentos), (skill, argumentos))

    def test_abrir_aqui(self):
        for texto, app in {"Abra o Zed aqui": "zed", "Abre o terminal aqui.": "terminal"}.items():
            with self.subTest(texto=texto):
                achou = interpretar(texto)
                self.assertEqual((achou.skill, achou.argumentos), ("abrir_aqui", {"app": app}))

    def test_regras_antigas_continuam(self):
        self.assertEqual(interpretar("Copie o arquivo relatório para Fotos").skill, "copiar")
        self.assertEqual(interpretar("Abra o Zed").skill, "abrir_app")
