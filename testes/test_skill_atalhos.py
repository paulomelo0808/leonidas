import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.arquivos import navegacao
from leonidas.confirmacao import Gerente
from leonidas.router import interpretar
from leonidas.skills import arquivos as base


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.leo = self.home / "Trabalho" / "Leonidas"
        self.fotos = self.home / "Fotos"
        self.leo.mkdir(parents=True)
        self.fotos.mkdir()
        (self.fotos / "relatorio.txt").write_text("rel")
        self.janela = mock.Mock()
        for troca in (
            mock.patch.object(base, "_home", return_value=self.home),
            mock.patch.object(base, "_navegacao", navegacao.Navegacao()),
            mock.patch.object(base, "_janela", self.janela),
            mock.patch.object(despacho, "_gerente", Gerente()),
        ):
            troca.start()
            self.addCleanup(troca.stop)

    def dizer(self, texto):
        return despacho.processar(texto)


class TestAtalhos(Base):
    def test_cria_com_a_pasta_atual(self):
        base._navegacao.lembrar(self.leo)
        self.assertEqual(
            self.dizer("Chame esta pasta de projetos"), "Pronto, projetos agora abre Leonidas."
        )

    def test_sem_pasta_atual(self):
        self.assertEqual(self.dizer("Chame esta pasta de projetos"), "Abra uma pasta primeiro.")

    def test_abre_pelo_atalho(self):
        base._navegacao.lembrar(self.leo)
        self.dizer("Salve esta pasta como projetos")
        base._navegacao.esquecer()
        self.dizer("Abra a pasta projetos")
        self.janela.ir_para.assert_called_with(self.leo)
        self.assertEqual(base._navegacao.atual(), self.leo)

    def test_atalho_serve_de_destino(self):
        base._navegacao.lembrar(self.leo)
        self.dizer("Chame esta pasta de projetos")
        pergunta = self.dizer("Copie o arquivo relatório para projetos")
        self.assertIn("para Leonidas", pergunta)

    def test_atualiza_um_atalho_existente(self):
        base._navegacao.lembrar(self.leo)
        self.dizer("Chame esta pasta de projetos")
        base._navegacao.lembrar(self.fotos)
        resposta = self.dizer("Chame esta pasta de projetos")
        self.assertEqual(
            resposta, "Atualizei o atalho projetos; antes abria Leonidas, agora abre Fotos."
        )

    def test_recusa_nome_reservado(self):
        base._navegacao.lembrar(self.leo)
        self.assertIn("outro significado", self.dizer("Chame esta pasta de aqui"))

    def test_esquecer(self):
        base._navegacao.lembrar(self.leo)
        self.dizer("Chame esta pasta de projetos")
        self.assertEqual(self.dizer("Esqueça o atalho projetos"), "Esqueci o atalho projetos.")
        self.assertEqual(
            self.dizer("Esqueça o atalho projetos"), "Não tenho um atalho chamado projetos."
        )
        self.assertTrue(self.leo.is_dir())  # a pasta em si não é mexida

    def test_listar(self):
        self.assertIn("ainda não tem atalhos", self.dizer("Quais são os meus atalhos"))
        base._navegacao.lembrar(self.leo)
        self.dizer("Chame esta pasta de projetos")
        self.assertEqual(
            self.dizer("Quais são os meus atalhos"),
            "Você tem um atalho: projetos, que abre Leonidas.",
        )
        base._navegacao.lembrar(self.fotos)
        self.dizer("Chame esta pasta de fotos de viagem")
        self.assertEqual(
            self.dizer("Liste os atalhos"),
            "Você tem 2 atalhos: fotos de viagem, que abre Fotos; projetos, que abre Leonidas.",
        )


class TestRegras(unittest.TestCase):
    def test_regras(self):
        casos = {
            "Chame esta pasta de projetos": ("criar_atalho", {"apelido": "projetos"}),
            "Salve esta pasta como meus projetos": ("criar_atalho", {"apelido": "meus projetos"}),
            "Chame a pasta atual de testes.": ("criar_atalho", {"apelido": "testes"}),
            "Esqueça o atalho projetos": ("esquecer_atalho", {"apelido": "projetos"}),
            "Apague o atalho meus projetos": ("esquecer_atalho", {"apelido": "meus projetos"}),
            "Quais são os meus atalhos": ("listar_atalhos", {}),
            "Liste os atalhos": ("listar_atalhos", {}),
            "Quais atalhos eu tenho": ("listar_atalhos", {}),
            "Lista meus atalhos": ("listar_atalhos", {}),
            "Esqueça a pasta atual": ("esquecer_pasta", {}),
            "Apague o arquivo relatório": ("excluir", {"tipo": "arquivo", "nome": "relatorio"}),
        }
        for texto, (skill, argumentos) in casos.items():
            with self.subTest(texto=texto):
                achou = interpretar(texto)
                self.assertEqual((achou.skill, achou.argumentos), (skill, argumentos))