import unittest
from unittest.mock import patch

from leonidas import despacho
from leonidas.encerrar import Encerrar


class Falso:

    def __init__(self, falha=False, correcoes=None):
       self.chamadas, self.falha, self.correcoes = [], falha, correcoes or {}

    def corrigir(self, ouvido):
      return self.correcoes.get(ouvido.strip())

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


    def test_resposta_de_recusa_conta_como_falha(self):
        falso = self._usar(Falso())
        with patch.object(despacho, "_tratar", return_value="Não encontrei esse app."):
            despacho.processar("abre o foo")
        self.assertFalse(falso.chamadas[0][2])

    def test_nao_no_meio_da_resposta_e_sucesso(self):
        falso = self._usar(Falso())
        with patch.object(despacho, "_tratar", return_value="Chrome não está aberto."):
            despacho.processar("verifique se o chrome está aberto")
        self.assertTrue(falso.chamadas[0][2])


    def test_voz_executa_a_correcao_aprendida_e_registra_o_que_foi_ouvido(self):
        falso = self._usar(Falso(correcoes={"repita bom dia": "diga boa noite"}))
        self.assertEqual(despacho.processar("repita bom dia", por_voz=True), "boa noite")
        self.assertEqual(falso.chamadas[0][:3], ("repita bom dia", "eco", True))

    def test_texto_digitado_nao_passa_pela_correcao(self):
        self._usar(Falso(correcoes={"repita bom dia": "diga boa noite"}))
        self.assertEqual(despacho.processar("repita bom dia"), "bom dia")

    def test_falha_ao_consultar_correcoes_nao_derruba_o_comando(self):
        class Quebrado(Falso):
            def corrigir(self, ouvido):
                raise RuntimeError("banco indisponível")

        falso = self._usar(Quebrado())
        with self.assertLogs("leonidas.despacho", "ERROR"):
            self.assertEqual(despacho.processar("repita bom dia", por_voz=True), "bom dia")
        self.assertEqual(len(falso.chamadas), 1)
        