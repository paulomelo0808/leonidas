import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.apps.indice import App
from leonidas.arquivos import navegacao
from leonidas.skills import apps as programas
from leonidas.skills import arquivos as base
from leonidas.skills import arquivos_abrir_com as modulo


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.pasta = self.home / "Projeto"
        self.pasta.mkdir(parents=True)
        self.arquivo = self.home / "nota.txt"
        self.arquivo.write_text("oi")
        self.app = App("zed", "Zed", Path("/usr/share/applications/zed.desktop"), ("zed",))
        self.lancar = mock.Mock(return_value=True)
        self.janela = mock.Mock()
        for troca in (
            mock.patch.object(base, "_home", return_value=self.home),
            mock.patch.object(base, "_navegacao", navegacao.Navegacao()),
            mock.patch.object(base, "_janela", self.janela),
            mock.patch.object(programas, "_encontrar", return_value=self.app),
            mock.patch.object(modulo, "lancar", self.lancar),
            mock.patch.object(modulo, "ler_entrada", return_value={"Exec": "zed %U"}),
        ):
            troca.start()
            self.addCleanup(troca.stop)

    def dizer(self, texto):
        return despacho.processar(texto)


class TestAbrirCom(Base):
    def test_pasta_no_programa(self):
        resposta = self.dizer("Abra a pasta Projeto no Zed")
        self.lancar.assert_called_once_with(self.app, (self.pasta,))
        self.assertIn("Projeto", resposta)
        self.assertIn("Zed", resposta)
        self.janela.ir_para.assert_not_called()

    def test_arquivo_com_o_programa(self):
        self.dizer("Abra o arquivo nota com o Zed.")
        self.lancar.assert_called_once_with(self.app, (self.arquivo,))

    def test_nome_inteiro_existente_tem_prioridade(self):
        pasta = self.home / "Projetos em andamento"
        pasta.mkdir()
        self.dizer("Abra a pasta Projetos em andamento")
        self.janela.ir_para.assert_called_once_with(pasta)
        self.lancar.assert_not_called()

    def test_programa_inexistente(self):
        with mock.patch.object(programas, "_encontrar", return_value=None):
            resposta = self.dizer("Abra a pasta Projeto no Fantasma")
        self.assertIn("Não encontrei um programa", resposta)
        self.lancar.assert_not_called()

    def test_item_inexistente(self):
        resposta = self.dizer("Abra a pasta Fantasma no Zed")
        self.assertIn("Não encontrei a pasta", resposta)
        self.lancar.assert_not_called()

    def test_programa_que_nao_abre_arquivos(self):
        with mock.patch.object(modulo, "ler_entrada", return_value={"Exec": "gnome-calculator"}):
            resposta = self.dizer("Abra a pasta Projeto na Calculadora")
        self.assertIn("não abre", resposta)
        self.lancar.assert_not_called()

    def test_falha_ao_lancar(self):
        self.lancar.return_value = False
        self.assertIn("Não consegui", self.dizer("Abra a pasta Projeto no Zed"))
