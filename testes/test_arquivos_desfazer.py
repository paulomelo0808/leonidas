import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from leonidas.arquivos import acoes, compactacao, historico
from leonidas.arquivos import lixeira as cesto
from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.lixeira import ItemLixeira


def _ok(*argumentos, **opcoes):
    return SimpleNamespace(returncode=0, stdout="", stderr="")


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.a = self.home / "A"
        self.b = self.home / "B"
        self.a.mkdir(parents=True)
        self.b.mkdir()
        self.nota = self.a / "nota.txt"
        self.nota.write_text("oi")
        self.historico = historico.Historico()
        troca = mock.patch.object(historico, "HISTORICO", self.historico)
        troca.start()
        self.addCleanup(troca.stop)

    def desfazer(self):
        entrada = self.historico.ultima()
        self.assertIsNotNone(entrada)
        with self.historico.pausado():
            entrada.desfazer()
        return entrada


class TestCopiar(Base):
    def test_desfazer_manda_a_copia_para_a_lixeira(self):
        copia = acoes.copiar(self.nota, self.b, self.home)
        with mock.patch.object(acoes, "lixeira") as lixeira:
            entrada = self.desfazer()
        lixeira.assert_called_once_with(copia, self.home)
        self.assertIn("cópia", entrada.pergunta)
        self.assertTrue(self.nota.exists())


class TestMover(Base):
    def test_desfazer_volta_o_arquivo(self):
        acoes.mover(self.nota, self.b, self.home)
        entrada = self.desfazer()
        self.assertTrue(self.nota.exists())
        self.assertFalse((self.b / "nota.txt").exists())
        self.assertEqual(entrada.pergunta, "Desfazer: mover nota.txt de volta para A?")
        self.assertEqual(entrada.sucesso, "Voltei nota.txt para A.")

    def test_nao_desfaz_se_o_lugar_foi_ocupado(self):
        acoes.mover(self.nota, self.b, self.home)
        self.nota.write_text("outro")
        with self.assertRaises(ErroAcao):
            self.desfazer()
        self.assertEqual(self.nota.read_text(), "outro")
        self.assertTrue((self.b / "nota.txt").exists())

    def test_o_desfazer_nao_entra_no_historico(self):
        acoes.mover(self.nota, self.b, self.home)
        entrada = self.desfazer()
        self.assertIs(self.historico.ultima(), entrada)


class TestRenomear(Base):
    def test_desfazer_volta_o_nome(self):
        acoes.renomear(self.nota, "novo.txt", self.home)
        entrada = self.desfazer()
        self.assertTrue(self.nota.exists())
        self.assertFalse((self.a / "novo.txt").exists())
        self.assertEqual(entrada.sucesso, "Voltei o nome para nota.txt.")


class TestCriar(Base):
    def test_pasta_vazia_vai_para_a_lixeira(self):
        nova = acoes.criar_pasta("Nova", self.b, self.home)
        with mock.patch.object(acoes, "lixeira") as lixeira:
            self.desfazer()
        lixeira.assert_called_once_with(nova, self.home)

    def test_pasta_com_conteudo_nao_e_desfeita(self):
        nova = acoes.criar_pasta("Nova", self.b, self.home)
        (nova / "x.txt").write_text("x")
        with mock.patch.object(acoes, "lixeira") as lixeira, self.assertRaises(ErroAcao):
            self.desfazer()
        lixeira.assert_not_called()

    def test_arquivo_vazio_sim_arquivo_escrito_nao(self):
        vazio = acoes.criar_arquivo("a.txt", self.b, self.home)
        with mock.patch.object(acoes, "lixeira") as lixeira:
            self.desfazer()
        lixeira.assert_called_once_with(vazio, self.home)
        escrito = acoes.criar_arquivo("b.txt", self.b, self.home)
        escrito.write_text("conteudo")
        with mock.patch.object(acoes, "lixeira") as lixeira, self.assertRaises(ErroAcao):
            self.desfazer()
        lixeira.assert_not_called()


class TestLixeira(Base):
    def test_excluir_se_desfaz_recuperando_da_lixeira(self):
        acoes.lixeira(self.nota, self.home, rodar=_ok)
        item = ItemLixeira("nota.txt", self.nota, "2026-11-18T10:00:00")
        with mock.patch.object(cesto, "listar", return_value=[item]) as listar, mock.patch.object(
            cesto, "recuperar"
        ) as recuperar:
            entrada = self.desfazer()
        listar.assert_called_once_with(self.home)
        recuperar.assert_called_once_with(item, self.home)
        self.assertEqual(entrada.sucesso, "Recuperei nota.txt.")

    def test_item_que_nao_esta_mais_na_lixeira(self):
        acoes.lixeira(self.nota, self.home, rodar=_ok)
        with mock.patch.object(cesto, "listar", return_value=[]):
            with self.assertRaises(ErroAcao):
                self.desfazer()

    def test_recuperar_se_desfaz_mandando_de_volta(self):
        item = ItemLixeira("volta.txt", self.a / "volta.txt", "2026-11-18T10:00:00")
        cesto.recuperar(item, self.home, rodar=_ok)
        with mock.patch.object(acoes, "lixeira") as lixeira:
            entrada = self.desfazer()
        lixeira.assert_called_once_with(item.original, self.home)
        self.assertIn("de volta para a lixeira", entrada.pergunta)


class TestCompactar(Base):
    def test_compactar_e_extrair_se_desfazem_pela_lixeira(self):
        zip_ = compactacao.compactar(self.nota, self.home)
        with mock.patch.object(acoes, "lixeira") as lixeira:
            self.desfazer()
        lixeira.assert_called_once_with(zip_, self.home)
        pasta = compactacao.extrair(zip_, self.home)
        with mock.patch.object(acoes, "lixeira") as lixeira:
            self.desfazer()
        lixeira.assert_called_once_with(pasta, self.home)