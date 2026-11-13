import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.arquivos import lixeira, navegacao
from leonidas.arquivos.lixeira import ItemLixeira
from leonidas.skills import arquivos as base


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.docs = self.home / "Documentos"
        self.docs.mkdir(parents=True)
        for troca in (
            mock.patch.object(base, "_home", return_value=self.home),
            mock.patch.object(base, "_navegacao", navegacao.Navegacao()),
        ):
            troca.start()
            self.addCleanup(troca.stop)
        self.addCleanup(despacho.processar, "não")  # não deixa confirmação pendente

    def dizer(self, texto):
        return despacho.processar(texto)


class TestCriar(Base):
    def test_cria_pasta_na_pasta_dita_com_maiusculas_e_acentos(self):
        resposta = self.dizer("Crie a pasta Relatório dentro de Documentos.")
        self.assertTrue((self.docs / "Relatório").is_dir())
        self.assertIn("Relatório", resposta)

    def test_cria_na_pasta_atual_da_navegacao(self):
        base._navegacao.lembrar(self.docs)
        self.dizer("Crie a pasta Notas")
        self.dizer("Crie a pasta Outras aqui")
        self.assertTrue((self.docs / "Notas").is_dir())
        self.assertTrue((self.docs / "Outras").is_dir())

    def test_sem_pasta_atual_pergunta_onde(self):
        resposta = self.dizer("Crie a pasta Notas")
        self.assertIn("Em qual pasta", resposta)
        self.assertFalse((self.home / "Notas").exists())

    def test_cria_arquivo_com_ponto_falado(self):
        self.dizer("Crie o arquivo ideias ponto txt dentro de Documentos")
        self.assertTrue((self.docs / "ideias.txt").is_file())

    def test_nao_sobrescreve(self):
        (self.docs / "Notas").mkdir()
        resposta = self.dizer("Crie a pasta Notas dentro de Documentos")
        self.assertIn("Já existe", resposta)

    def test_pasta_inexistente(self):
        resposta = self.dizer("Crie a pasta Notas dentro de Fantasma")
        self.assertIn("Não encontrei", resposta)


class TestRenomear(Base):
    def setUp(self):
        super().setUp()
        self.arquivo = self.docs / "relatorio.txt"
        self.arquivo.write_text("oi")

    def test_pergunta_mantem_extensao_e_renomeia_no_sim(self):
        pergunta = self.dizer("Renomeie o arquivo relatório para Final")
        self.assertIn("Final.txt", pergunta)
        self.assertTrue(self.arquivo.exists())
        self.dizer("sim")
        self.assertFalse(self.arquivo.exists())
        self.assertEqual((self.docs / "Final.txt").read_text(), "oi")

    def test_nao_renomeia_com_nao(self):
        self.dizer("Renomeie o arquivo relatório para Final")
        self.dizer("não")
        self.assertTrue(self.arquivo.exists())

    def test_extensao_dita_vale(self):
        pergunta = self.dizer("Renomeie o arquivo relatório para Final ponto md")
        self.assertIn("Final.md", pergunta)
        self.dizer("sim")
        self.assertTrue((self.docs / "Final.md").exists())

    def test_nome_ja_existente(self):
        (self.docs / "Final.txt").write_text("x")
        self.dizer("Renomeie o arquivo relatório para Final")
        resposta = self.dizer("sim")
        self.assertIn("Já existe", resposta)
        self.assertTrue(self.arquivo.exists())


class TestLixeira(Base):
    def item(self):
        return ItemLixeira("leo.ino", self.home / "leo-robo" / "leo.ino", "2026-11-11T13:50:55")

    def test_abrir(self):
        with mock.patch.object(lixeira, "abrir") as abrir:
            self.dizer("Abra a lixeira")
        abrir.assert_called_once()

    def test_esvaziar_pergunta_a_quantidade_e_so_apaga_com_sim(self):
        with mock.patch.object(lixeira, "contar", return_value=137), mock.patch.object(
            lixeira, "esvaziar"
        ) as esvaziar:
            pergunta = self.dizer("Esvazie a lixeira")
            esvaziar.assert_not_called()
            self.assertIn("137", pergunta)
            self.dizer("sim")
        esvaziar.assert_called_once()

    def test_esvaziar_com_nao_nao_apaga(self):
        with mock.patch.object(lixeira, "contar", return_value=3), mock.patch.object(
            lixeira, "esvaziar"
        ) as esvaziar:
            self.dizer("Esvazie a lixeira")
            self.dizer("não")
        esvaziar.assert_not_called()

    def test_lixeira_vazia(self):
        with mock.patch.object(lixeira, "contar", return_value=0):
            resposta = self.dizer("Esvazie a lixeira")
        self.assertIn("vazia", resposta)

    def test_recuperar_ultimo_pergunta_nome_e_pasta(self):
        with mock.patch.object(lixeira, "ultimo", return_value=self.item()), mock.patch.object(
            lixeira, "recuperar"
        ) as recuperar:
            pergunta = self.dizer("Recupere o último arquivo excluído")
            recuperar.assert_not_called()
            self.assertIn("leo.ino", pergunta)
            self.assertIn("leo-robo", pergunta)
            self.dizer("sim")
        recuperar.assert_called_once_with(self.item(), self.home)

    def test_nada_para_recuperar(self):
        with mock.patch.object(lixeira, "ultimo", return_value=None):
            resposta = self.dizer("Recupere o último arquivo excluído")
        self.assertIn("Não há", resposta)
