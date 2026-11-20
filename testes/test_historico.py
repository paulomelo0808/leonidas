import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas import banco, configuracao
from leonidas.banco import eventos
from leonidas.configuracao.leitor import PASTA_PADROES
from leonidas.historico import INTERVALO_PODA_S, Historico

DIA = 86400


class TestHistorico(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        self.agora = 1000 * DIA
        self.con = banco.abrir(self.pasta / "leonidas.db")
        self.addCleanup(self.con.close)
        self.historico = Historico(abrir=lambda: self.con, relogio=lambda: self.agora)

    def _retencao(self, dias=None):
        ambiente = {} if dias is None else {"LEONIDAS_SEGURANCA_RETENCAO_DIAS": str(dias)}
        config = configuracao.carregar(PASTA_PADROES, self.pasta / "sem_ajustes", ambiente)
        patcher = patch("leonidas.configuracao.atual", return_value=config)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_padrao_de_noventa_dias_e_registra(self):
        self._retencao()
        self.assertEqual(configuracao.atual().valor("seguranca.retencao_dias"), 90)
        self.historico.registrar("abre o chrome", "abrir_app", True, 120)
        linha = eventos.recentes(self.con)[0]
        self.assertEqual((linha["ouvido"], linha["skill"], linha["sucesso"], linha["duracao_ms"]),
                         ("abre o chrome", "abrir_app", 1, 120))
        self.assertEqual(linha["momento"], self.agora)

    def test_retencao_zero_nao_grava_e_apaga_o_que_havia(self):
        self._retencao(0)
        eventos.registrar(self.con, "antigo", "eco", True, 1, agora=self.agora - 5)
        self.historico.registrar("novo", "status", True, 1)
        self.assertEqual(eventos.recentes(self.con), [])

    def test_poda_no_primeiro_registro(self):
        self._retencao(30)
        eventos.registrar(self.con, "velho", "eco", True, 1, agora=self.agora - 40 * DIA)
        self.historico.registrar("novo", "status", True, 1)
        self.assertEqual([r["ouvido"] for r in eventos.recentes(self.con)], ["novo"])

    def test_poda_de_novo_so_depois_de_um_dia(self):
        self._retencao(30)
        self.historico.registrar("a", "eco", True, 1)
        eventos.registrar(self.con, "velho", "eco", True, 1, agora=self.agora - 40 * DIA)
        self.agora += 3600
        self.historico.registrar("b", "eco", True, 1)
        self.assertIn("velho", [r["ouvido"] for r in eventos.recentes(self.con, 10)])
        self.agora += INTERVALO_PODA_S
        self.historico.registrar("c", "eco", True, 1)
        self.assertNotIn("velho", [r["ouvido"] for r in eventos.recentes(self.con, 10)])

    def test_texto_ditado_nao_vai_para_o_banco(self):
        self._retencao()
        self.historico.registrar("anota que a senha é 1234", "anotar", True, 5)
        self.historico.registrar("repita meu segredo", "eco", True, 5)
        self.assertEqual([r["ouvido"] for r in eventos.recentes(self.con)],
                         ["uma repetição", "uma anotação"])
        