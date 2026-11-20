import unittest
from unittest.mock import patch

from leonidas import despacho
from leonidas.encerrar import Encerrar


class Falso:
    def __init__(self, falha=False):
        self.chamadas, self.falha = [], falha

    def registrar(self, ouvido, skill, sucesso, duracao_ms):
        if self.falha:
            raise RuntimeError("banco indisponível")
        self.chamadas.append((ouvido, skill, sucesso, duracao_ms))


class TestDespachoHistorico(unittest.TestCase):
    def _usar(self, falso):
        despacho.usar_historico(falso)
        self.addCleanup(despacho.usar_historico, None)
        return falso

    def test_comando_com_skill(self):
        falso = self._usar(Falso())
        self.assertEqual(despacho.processar("  repita bom dia "), "bom dia")
        (ouvido, skill, sucesso, duracao), = falso.chamadas
        self.assertEqual((ouvido, skill, sucesso), ("repita bom dia", "eco", True))
        self.assertGreaterEqual(duracao, 0)

    def test_nao_entendi_e_falha_sem_skill(self):
        falso = self._usar(Falso())
        self.assertEqual(despacho.processar("xyz", por_voz=True), "Não entendi.")
        self.assertEqual(falso.chamadas[0][:3], ("xyz", None, False))

    def test_excecao_vira_falha(self):
        falso = self._usar(Falso())
        with patch.object(despacho, "_tratar", side_effect=RuntimeError("boom")):
            self.assertEqual(despacho.processar("repita oi"), "Algo deu errado.")
        self.assertEqual(falso.chamadas[0][:3], ("repita oi", "eco", False))

    def test_encerrar_e_registrado_e_continua_subindo(self):
        falso = self._usar(Falso())
        with self.assertRaises(Encerrar):
            despacho.processar("sair")
        self.assertEqual(falso.chamadas[0][:3], ("sair", "sair", True))

    def test_falha_ao_registrar_nao_derruba_o_comando(self):
        self._usar(Falso(falha=True))
        with self.assertLogs("leonidas.despacho", "ERROR"):
            self.assertEqual(despacho.processar("repita bom dia"), "bom dia")

    def test_sem_historico_nada_muda(self):
        self.assertEqual(despacho.processar("repita bom dia"), "bom dia")
        