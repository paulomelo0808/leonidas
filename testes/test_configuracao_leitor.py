import tempfile
import unittest
from pathlib import Path

from leonidas.configuracao import carregar, todas
from leonidas.configuracao.leitor import PASTA_PADROES

LOG = "leonidas.configuracao.leitor"


class TestLeitor(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.padroes = Path(temporaria.name) / "padroes"
        self.ajustes = Path(temporaria.name) / "ajustes"
        self.padroes.mkdir()
        self.ajustes.mkdir()

    def _escrever(self, pasta, nome, texto):
        (pasta / nome).write_text(texto, encoding="utf-8")

    def _carregar(self, ambiente=None):
        return carregar(self.padroes, self.ajustes, ambiente or {})

    def test_sem_arquivos_usa_o_registro_e_avisa(self):
        with self.assertLogs(LOG, "WARNING"):
            config = self._carregar()
        self.assertEqual(config.valor("fala.velocidade"), 1.08)
        self.assertEqual(config.origem("fala.velocidade"), "registro")

    def test_padroes_sobrescrevem_o_registro(self):
        self._escrever(self.padroes, "fala.toml", "[fala]\nvelocidade = 1.2\n")
        with self.assertLogs(LOG, "WARNING"):  # voz.toml continua faltando
            config = self._carregar()
        self.assertEqual(config.valor("fala.velocidade"), 1.2)

    def test_ajustes_ficam_por_cima_dos_padroes(self):
        self._escrever(self.padroes, "fala.toml", "[fala]\nvelocidade = 1.2\n")
        self._escrever(self.ajustes, "fala.toml", "[fala]\nvelocidade = 0.9\n")
        with self.assertLogs(LOG, "WARNING"):
            config = self._carregar()
        self.assertEqual(config.valor("fala.velocidade"), 0.9)
        self.assertIn("ajustes", config.origem("fala.velocidade"))

    def test_ambiente_vence_tudo(self):
        self._escrever(self.ajustes, "fala.toml", "[fala]\nvelocidade = 0.9\n")
        with self.assertLogs(LOG, "WARNING"):
            config = self._carregar({"LEONIDAS_FALA_VELOCIDADE": "1.3"})
        self.assertEqual(config.valor("fala.velocidade"), 1.3)
        self.assertIn("LEONIDAS_FALA_VELOCIDADE", config.origem("fala.velocidade"))

    def test_toml_quebrado_cai_nos_padroes(self):
        self._escrever(self.ajustes, "fala.toml", "[fala\nvelocidade = =")
        with self.assertLogs(LOG, "WARNING") as registro:
            config = self._carregar()
        self.assertEqual(config.valor("fala.velocidade"), 1.08)
        self.assertTrue(any("fala.toml" in linha for linha in registro.output))

    def test_valor_fora_do_limite_e_ignorado(self):
        self._escrever(self.padroes, "fala.toml", "[fala]\nvelocidade = 1.2\n")
        self._escrever(self.ajustes, "fala.toml", "[fala]\nvelocidade = 9.0\n")
        with self.assertLogs(LOG, "WARNING"):
            config = self._carregar()
        self.assertEqual(config.valor("fala.velocidade"), 1.2)  # valia a camada de baixo

    def test_tipo_errado_e_ignorado(self):
        self._escrever(self.ajustes, "fala.toml", '[fala]\nvelocidade = "rápido"\n')
        with self.assertLogs(LOG, "WARNING"):
            config = self._carregar()
        self.assertEqual(config.valor("fala.velocidade"), 1.08)

    def test_booleano_nao_vale_como_numero(self):
        self._escrever(self.ajustes, "fala.toml", "[fala]\nvelocidade = true\n")
        with self.assertLogs(LOG, "WARNING"):
            config = self._carregar()
        self.assertEqual(config.valor("fala.velocidade"), 1.08)

    def test_inteiro_nao_aceita_fracao(self):
        self._escrever(self.ajustes, "voz.toml", "[voz]\nlimiar_minimo = 350.5\n")
        with self.assertLogs(LOG, "WARNING"):
            config = self._carregar()
        self.assertEqual(config.valor("voz.limiar_minimo"), 300)

    def test_chave_desconhecida_avisa_e_as_outras_valem(self):
        self._escrever(self.ajustes, "fala.toml", "[fala]\ninventada = 1\nvelocidade = 0.9\n")
        with self.assertLogs(LOG, "WARNING") as registro:
            config = self._carregar()
        self.assertTrue(any("fala.inventada" in linha for linha in registro.output))
        self.assertEqual(config.valor("fala.velocidade"), 0.9)

    def test_variavel_de_ambiente_invalida_e_ignorada(self):
        with self.assertLogs(LOG, "WARNING"):
            config = self._carregar({"LEONIDAS_FALA_VELOCIDADE": "rapido"})
        self.assertEqual(config.valor("fala.velocidade"), 1.08)

    def test_arquivo_de_ajustes_ausente_nao_avisa(self):
        with self.assertNoLogs(LOG, "WARNING"):
            carregar(PASTA_PADROES, self.ajustes, {})

    def test_arquivos_do_repositorio_batem_com_o_registro(self):
        config = carregar(PASTA_PADROES, self.ajustes, {})
        for opcao in todas():
            with self.subTest(chave=opcao.chave):
                self.assertEqual(config.valor(opcao.chave), opcao.padrao)
                self.assertTrue(config.origem(opcao.chave).endswith(f"{opcao.grupo}.toml"))

    def test_chave_desconhecida_no_valor_falha(self):
        with self.assertLogs(LOG, "WARNING"):
            config = self._carregar()
        with self.assertRaises(KeyError):
            config.valor("fala.nao_existe")