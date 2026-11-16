import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.arquivos import acoes, navegacao
from leonidas.confirmacao import Gerente
from leonidas.router import interpretar
from leonidas.skills import arquivos as base


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.docs = self.home / "Documentos"
        self.fotos = self.home / "Fotos"
        (self.docs / "sub").mkdir(parents=True)
        (self.fotos / "album").mkdir(parents=True)
        (self.docs / "nota.txt").write_text("docs")
        (self.fotos / "nota.txt").write_text("fotos")  # mesmo nome em duas pastas
        (self.docs / "relatorio.txt").write_text("rel")
        (self.docs / "sub" / "x.txt").write_text("x")
        for troca in (
            mock.patch.object(base, "_home", return_value=self.home),
            mock.patch.object(base, "_navegacao", navegacao.Navegacao()),
            mock.patch.object(despacho, "_gerente", Gerente()),
        ):
            troca.start()
            self.addCleanup(troca.stop)

    def dizer(self, texto):
        return despacho.processar(texto)


class TestOrigemComContexto(Base):
    def test_sem_pasta_atual_o_nome_repetido_e_ambiguo(self):
        self.assertIn("Achei 2", self.dizer("Exclua o arquivo nota"))

    def test_com_pasta_atual_vale_a_dela_e_a_pergunta_cita_a_pasta(self):
        base._navegacao.lembrar(self.docs)
        with mock.patch.object(acoes, "lixeira") as lixeira:
            pergunta = self.dizer("Exclua o arquivo nota")
            self.assertIn("nota.txt", pergunta)
            self.assertIn("da pasta Documentos", pergunta)
            lixeira.assert_not_called()
            self.dizer("sim")
        lixeira.assert_called_once_with(self.docs / "nota.txt", self.home)

    def test_renomear_tambem_usa_a_pasta_atual(self):
        base._navegacao.lembrar(self.docs)
        pergunta = self.dizer("Renomeie o arquivo nota para Final")
        self.assertIn("da pasta Documentos", pergunta)
        self.assertIn("Final.txt", pergunta)


class TestDestino(Base):
    def test_para_aqui(self):
        base._navegacao.lembrar(self.fotos)
        pergunta = self.dizer("Copie o arquivo relatório para aqui")
        self.assertIn("da pasta Documentos", pergunta)
        self.assertIn("para Fotos", pergunta)
        self.dizer("sim")
        self.assertEqual((self.fotos / "relatorio.txt").read_text(), "rel")

    def test_para_a_pasta_acima(self):
        base._navegacao.lembrar(self.docs / "sub")
        self.dizer("Mova o arquivo x para a pasta acima")
        self.dizer("sim")
        self.assertTrue((self.docs / "x.txt").exists())
        self.assertFalse((self.docs / "sub" / "x.txt").exists())

    def test_nao_ha_pasta_acima_da_home(self):
        base._navegacao.lembrar(self.home)
        resposta = self.dizer("Mova o arquivo relatório para a pasta acima")
        self.assertIn("Não há pasta acima", resposta)

    def test_aqui_sem_pasta_atual(self):
        resposta = self.dizer("Copie o arquivo relatório para aqui")
        self.assertIn("Abra uma pasta primeiro", resposta)

    def test_destino_com_barra(self):
        self.dizer("Copie o arquivo relatório para fotos barra album")
        self.dizer("sim")
        self.assertTrue((self.fotos / "album" / "relatorio.txt").exists())


class TestEsquecer(Base):
    def test_esquece_a_pasta_atual(self):
        base._navegacao.lembrar(self.docs)
        self.assertIn("esqueci", self.dizer("Esqueça a pasta atual"))
        self.assertIsNone(base._navegacao.atual())

    def test_sem_pasta_atual(self):
        self.assertIn("Não estou em nenhuma pasta", self.dizer("Esqueça a navegação"))


class TestRegrasEsquecer(unittest.TestCase):
    def test_variantes(self):
        for texto in ("Esqueça a pasta atual", "Esqueça a navegação", "Esquecer pasta", "Esquece a pasta"):
            with self.subTest(texto=texto):
                self.assertEqual(interpretar(texto).skill, "esquecer_pasta")
