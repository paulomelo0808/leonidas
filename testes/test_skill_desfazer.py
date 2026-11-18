import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.arquivos import acoes, historico, navegacao
from leonidas.confirmacao import Gerente
from leonidas.router import interpretar
from leonidas.skills import arquivos as base


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.origem = self.home / "Origem"
        self.destino = self.home / "Destino"
        self.baixados = self.home / "Downloads"
        self.docs = self.home / "Documentos"
        for pasta in (self.origem, self.destino, self.baixados, self.docs):
            pasta.mkdir(parents=True)
        self.nota = self.origem / "nota.txt"
        self.nota.write_text("oi")
        for nome in ("a.pdf", "b.pdf", "c.png"):
            (self.baixados / nome).write_text("x")
        for troca in (
            mock.patch.object(base, "_home", return_value=self.home),
            mock.patch.object(base, "_navegacao", navegacao.Navegacao()),
            mock.patch.object(despacho, "_gerente", Gerente()),
            mock.patch.object(historico, "HISTORICO", historico.Historico()),
        ):
            troca.start()
            self.addCleanup(troca.stop)

    def dizer(self, texto):
        return despacho.processar(texto)

    def mover_a_nota(self):
        self.dizer("Mova o arquivo nota para destino")
        self.dizer("sim")


class TestDesfazer(Base):
    def test_sem_nada_para_desfazer(self):
        self.assertEqual(
            self.dizer("Desfaça a última ação"),
            "Não tenho nenhuma ação com arquivos para desfazer.",
        )

    def test_desfaz_um_mover(self):
        self.mover_a_nota()
        self.assertFalse(self.nota.exists())
        pergunta = self.dizer("Desfaça a última ação")
        self.assertEqual(
            pergunta, "Desfazer: mover nota.txt de volta para Origem? Diga sim ou não."
        )
        self.assertEqual(self.dizer("sim"), "Voltei nota.txt para Origem.")
        self.assertTrue(self.nota.exists())
        self.assertFalse((self.destino / "nota.txt").exists())
        # já foi desfeito: não há mais o que desfazer
        self.assertIn("Não tenho nenhuma ação", self.dizer("Desfaça a última ação"))

    def test_nao_deixa_tudo_como_esta_e_a_acao_continua_na_lista(self):
        self.mover_a_nota()
        self.dizer("Desfaça a última ação")
        self.dizer("não")
        self.assertTrue((self.destino / "nota.txt").exists())
        self.assertIn("Desfazer: mover", self.dizer("Desfaça a última ação"))

    def test_quando_nao_da_mais_explica_e_tira_da_lista(self):
        self.mover_a_nota()
        self.nota.write_text("outro")  # alguém ocupou o lugar
        self.dizer("Desfaça a última ação")
        self.assertIn("Já existe nota.txt", self.dizer("sim"))
        self.assertIn("Não tenho nenhuma ação", self.dizer("Desfaça a última ação"))

    def test_renomear(self):
        self.dizer("Renomeie o arquivo nota para Final")
        self.dizer("sim")
        pergunta = self.dizer("Desfaça a última ação")
        self.assertEqual(
            pergunta, "Desfazer: voltar Final.txt para o nome nota.txt? Diga sim ou não."
        )
        self.assertEqual(self.dizer("sim"), "Voltei o nome para nota.txt.")
        self.assertTrue(self.nota.exists())

    def test_criar_pasta(self):
        self.dizer("Crie a pasta Nova dentro de Destino")
        pergunta = self.dizer("Desfaça a última ação")
        self.assertEqual(
            pergunta,
            "Desfazer: mandar a pasta Nova, que acabei de criar, para a lixeira? Diga sim ou não.",
        )
        with mock.patch.object(acoes, "lixeira") as lixeira:
            self.assertEqual(self.dizer("sim"), "Mandei a pasta Nova para a lixeira.")
        lixeira.assert_called_once_with(self.destino / "Nova", self.home)

    def test_lote_mover_desfaz_tudo_de_uma_vez(self):
        self.dizer("Mova todos os PDFs de Downloads para Documentos")
        self.dizer("sim")
        self.assertEqual(sorted(p.name for p in self.docs.iterdir()), ["a.pdf", "b.pdf"])
        pergunta = self.dizer("Desfaça a última ação")
        self.assertEqual(
            pergunta, "Desfazer: mover de volta 2 PDFs para Downloads? Diga sim ou não."
        )
        self.assertEqual(self.dizer("sim"), "Voltei 2 PDFs para Downloads.")
        self.assertEqual(list(self.docs.iterdir()), [])
        self.assertTrue((self.baixados / "a.pdf").exists())
        self.assertTrue((self.baixados / "b.pdf").exists())

    def test_lote_copiar_manda_as_copias_para_a_lixeira(self):
        self.dizer("Copie todas as imagens de Downloads para Documentos")
        self.dizer("sim")
        pergunta = self.dizer("Desfaça a última ação")
        self.assertEqual(
            pergunta,
            "Desfazer: mandar para a lixeira 1 cópia feita em Documentos? Diga sim ou não.",
        )
        with mock.patch.object(acoes, "lixeira") as lixeira:
            self.assertEqual(self.dizer("sim"), "Mandei as cópias para a lixeira.")
        lixeira.assert_called_once_with(self.docs / "c.png", self.home)


class TestRegras(unittest.TestCase):
    def test_variantes(self):
        for texto in (
            "Desfaça a última ação",
            "Desfazer essa operação",
            "Desfaz isso",
            "Desfaça a última alteração.",
        ):
            with self.subTest(texto=texto):
                self.assertEqual(interpretar(texto).skill, "desfazer_acao")

    def test_as_outras_regras_de_desfazer_continuam(self):
        self.assertNotEqual(interpretar("Desfaz a última anotação").skill, "desfazer_acao")
        self.assertEqual(interpretar("Desfaça a última exclusão").skill, "recuperar_ultimo")