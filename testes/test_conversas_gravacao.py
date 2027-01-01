import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas import configuracao, historico
from leonidas.banco import abrir, conversas
from leonidas.configuracao.leitor import PASTA_PADROES
from leonidas.encerrar import Encerrar
from leonidas.interface.estado import Publicador


class TestGravacao(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        casa = Path(temporaria.name)
        config = configuracao.carregar(PASTA_PADROES, casa / "sem_ajustes", {})
        self.enterContext(patch("leonidas.configuracao.atual", return_value=config))
        arquivo = casa / "leonidas.db"
        self.hist = historico.Historico(abrir=lambda: abrir(arquivo))
        self.publicador = Publicador(guardar=self.hist.guardar_conversa)
        self.con = abrir(arquivo)
        self.addCleanup(self.con.close)

    def conversar(self, pedido, resposta, origem="voz"):
        self.publicador.conversa(lambda _: resposta, origem)(pedido)
        linha = conversas.listar(self.con)[0]
        return linha["origem"], linha["pedido"], linha["resposta"]

    def test_grava_voz_e_web(self):
        self.assertEqual(self.conversar("abra o zed", "Abrindo Zed."),
                         ("voz", "abra o zed", "Abrindo Zed."))
        self.assertEqual(self.conversar("oi", "Olá.", "web")[0], "web")

    def test_nao_guarda_o_ditado(self):
        self.assertEqual(self.conversar("repita minha senha", "minha senha")[1:],
                         ("uma repetição", "Repeti."))
        self.assertEqual(self.conversar("Leonidas", "Anotei no Inbox: segredo.")[1:],
                         ("Leonidas", "Anotação tratada."))

    def test_agenda_sem_compromissos(self):
        self.assertEqual(self.conversar("o que tenho hoje", "Dentista às 9.")[2],
                         "Consultei a agenda.")

    def test_grava_a_despedida(self):
        def sair(_):
            raise Encerrar("Até logo.")

        with self.assertRaises(Encerrar):
            self.publicador.conversa(sair)("sair")
        self.assertEqual(conversas.listar(self.con)[0]["resposta"], "Até logo.")

    def test_falha_no_banco_nao_derruba(self):
        def quebrado(*_):
            raise OSError("disco cheio")

        with self.assertLogs("leonidas.interface.estado", "ERROR"):
            resposta = Publicador(guardar=quebrado).conversa(lambda _: "Feito.")("oi")
        self.assertEqual(resposta, "Feito.")
