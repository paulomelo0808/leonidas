import subprocess
import unittest
from unittest import mock

from leonidas import cerebro
from leonidas.despacho import processar


def _resultado(saida="", codigo=0, erro=""):
    return subprocess.CompletedProcess(args=[], returncode=codigo, stdout=saida, stderr=erro)


@mock.patch("leonidas.cerebro.shutil.which", return_value="/usr/bin/hermes")
class TestCerebro(unittest.TestCase):
    def setUp(self):
        antes = cerebro.ATIVO
        cerebro.ATIVO = True
        self.addCleanup(setattr, cerebro, "ATIVO", antes)

    @mock.patch("leonidas.cerebro.subprocess.run")
    def test_devolve_resposta_e_restringe_ferramentas(self, run, _which):
        run.return_value = _resultado("Uma API é...\n")
        self.assertEqual(cerebro.perguntar("o que é uma api"), "Uma API é...")
        comando = run.call_args.args[0]
        self.assertIn("--oneshot=o que é uma api", comando)
        self.assertEqual(comando[comando.index("-t") + 1], "leonidas")

    @mock.patch("leonidas.cerebro.subprocess.run")
    def test_texto_com_hifen_vira_valor_da_opcao(self, run, _which):
        run.return_value = _resultado("ok")
        cerebro.perguntar("--yolo")
        comando = run.call_args.args[0]
        self.assertIn("--oneshot=--yolo", comando)
        self.assertNotIn("--yolo", comando)

    @mock.patch("leonidas.cerebro.subprocess.run")
    def test_codigo_de_erro_devolve_none(self, run, _which):
        run.return_value = _resultado("", codigo=1, erro="falhou")
        self.assertIsNone(cerebro.perguntar("oi"))

    @mock.patch("leonidas.cerebro.subprocess.run")
    def test_timeout_devolve_none(self, run, _which):
        run.side_effect = subprocess.TimeoutExpired("hermes", 1)
        self.assertIsNone(cerebro.perguntar("oi"))

    @mock.patch("leonidas.cerebro.subprocess.run")
    def test_texto_vazio_nao_chama_o_hermes(self, run, _which):
        self.assertIsNone(cerebro.perguntar("   "))
        run.assert_not_called()


class TestFallback(unittest.TestCase):
    @mock.patch("leonidas.despacho.cerebro.perguntar", return_value="resposta do hermes")
    def test_frase_desconhecida_vai_ao_cerebro(self, perguntar):
        self.assertEqual(processar("blá blá blá"), "resposta do hermes")
        perguntar.assert_called_once_with("blá blá blá")

    @mock.patch("leonidas.despacho.cerebro.perguntar", return_value=None)
    def test_sem_cerebro_mantem_nao_entendi(self, _perguntar):
        self.assertEqual(processar("blá blá blá"), "Não entendi.")

    @mock.patch("leonidas.despacho.cerebro.perguntar")
    def test_regra_conhecida_nao_chama_o_cerebro(self, perguntar):
        processar("repita teste")
        perguntar.assert_not_called()
