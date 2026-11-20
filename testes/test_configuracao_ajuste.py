import tempfile
import tomllib
import unittest
from pathlib import Path

from leonidas.configuracao import Opcao, ajuste

LOG = "leonidas.configuracao"


class TestAjuste(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        self.arquivo = self.pasta / "fala.toml"

    def _ajustar(self, sentido, ambiente=None):
        return ajuste.ajustar("fala.velocidade", sentido, pasta_ajustes=self.pasta,
                              ambiente=ambiente or {})

    def _gravado(self):
        with self.arquivo.open("rb") as arquivo:
            return tomllib.load(arquivo)["fala"]["velocidade"]

    def test_consultar(self):
        resposta = ajuste.consultar("fala.velocidade", pasta_ajustes=self.pasta, ambiente={})
        self.assertEqual(resposta, "Velocidade da fala em 1,08.")

    def test_mais_rapido_diminui_o_numero(self):
        resposta = self._ajustar(-1)
        self.assertEqual(self._gravado(), 1.03)
        self.assertEqual(resposta, "Ok, mais rápido. Velocidade da fala de 1,08 para 1,03.")

    def test_mais_devagar_aumenta_o_numero(self):
        self.assertEqual(self._ajustar(+1), "Ok, mais devagar. Velocidade da fala de 1,08 para 1,13.")
        self.assertEqual(self._gravado(), 1.13)

    def test_passos_sucessivos_acumulam(self):
        for _ in range(3):
            self._ajustar(-1)
        self.assertEqual(self._gravado(), 0.93)

    def test_limite_minimo_nao_grava_nada(self):
        self.arquivo.write_text("[fala]\nvelocidade = 0.8\n", encoding="utf-8")
        resposta = self._ajustar(-1)
        self.assertIn("já está no limite", resposta)
        self.assertEqual(self._gravado(), 0.8)

    def test_limite_maximo_e_clamp(self):
        self.arquivo.write_text("[fala]\nvelocidade = 1.48\n", encoding="utf-8")
        self._ajustar(+1)
        self.assertEqual(self._gravado(), 1.5)
        self.assertIn("já está no limite", self._ajustar(+1))

    def test_preserva_o_resto_do_arquivo(self):
        self.arquivo.write_text('[outro]\nx = 1\nnome = "ok"\n\n[fala]\nvelocidade = 1.2\n',
                                encoding="utf-8")
        self._ajustar(-1)
        with self.arquivo.open("rb") as arquivo:
            dados = tomllib.load(arquivo)
        self.assertEqual(dados["outro"], {"x": 1, "nome": "ok"})
        self.assertEqual(dados["fala"]["velocidade"], 1.15)

    def test_arquivo_quebrado_nao_e_sobrescrito(self):
        self.arquivo.write_text("[fala\nvelocidade = =", encoding="utf-8")
        with self.assertLogs(LOG, "WARNING"):
            resposta = self._ajustar(-1)
        self.assertEqual(resposta, "Não consegui gravar o ajuste.")
        self.assertEqual(self.arquivo.read_text(encoding="utf-8"), "[fala\nvelocidade = =")

    def test_variavel_de_ambiente_mandando_e_avisada(self):
        resposta = self._ajustar(-1, ambiente={"LEONIDAS_FALA_VELOCIDADE": "1.2"})
        self.assertIn("variável de ambiente", resposta)
        self.assertEqual(self._gravado(), 1.15)

    def test_recusa_o_que_nao_e_por_voz(self):
        with self.assertRaises(ValueError):
            ajuste.ajustar("voz.limiar_minimo", +1, pasta_ajustes=self.pasta, ambiente={})
        with self.assertRaises(ValueError):
            ajuste.consultar("voz.wake_limiar", pasta_ajustes=self.pasta, ambiente={})
        self.assertFalse((self.pasta / "voz.toml").exists())

    def test_nao_deixa_arquivo_temporario(self):
        self._ajustar(-1)
        self.assertEqual([p.name for p in self.pasta.iterdir()], ["fala.toml"])

    def test_definir_valor_exato(self):
        resposta = ajuste.definir("fala.velocidade", 1.1, pasta_ajustes=self.pasta, ambiente={})
        self.assertEqual(resposta, "Ok. Velocidade da fala de 1,08 para 1,1.")
        self.assertEqual(self._gravado(), 1.1)

    def test_definir_o_valor_que_ja_esta(self):
        resposta = ajuste.definir("fala.velocidade", 1.08, pasta_ajustes=self.pasta, ambiente={})
        self.assertEqual(resposta, "Velocidade da fala já está em 1,08.")
        self.assertFalse(self.arquivo.exists())

    def test_definir_fora_do_limite_nao_grava(self):
        resposta = ajuste.definir("fala.velocidade", 9, pasta_ajustes=self.pasta, ambiente={})
        self.assertEqual(resposta, "Não dá. Velocidade da fala vai de 0,8 a 1,5.")
        self.assertFalse(self.arquivo.exists())

    def test_restaurar_tira_o_ajuste_e_o_arquivo_vazio(self):
        self._ajustar(+1)
        resposta = ajuste.restaurar("fala.velocidade", pasta_ajustes=self.pasta, ambiente={})
        self.assertEqual(resposta, "Ok. Velocidade da fala voltou ao padrão, 1,08.")
        self.assertFalse(self.arquivo.exists())

    def test_restaurar_preserva_o_resto_do_arquivo(self):
        self.arquivo.write_text("[outro]\nx = 1\n\n[fala]\nvelocidade = 1.2\n", encoding="utf-8")
        ajuste.restaurar("fala.velocidade", pasta_ajustes=self.pasta, ambiente={})
        with self.arquivo.open("rb") as arquivo:
            self.assertEqual(tomllib.load(arquivo), {"outro": {"x": 1}})

    def test_restaurar_sem_ajuste(self):
        resposta = ajuste.restaurar("fala.velocidade", pasta_ajustes=self.pasta, ambiente={})
        self.assertEqual(resposta, "Velocidade da fala já está no padrão, 1,08.")

    def test_restaurar_com_arquivo_quebrado_nao_mexe(self):
        self.arquivo.write_text("[fala\nvelocidade = =", encoding="utf-8")
        with self.assertLogs(LOG, "ERROR"):
            resposta = ajuste.restaurar("fala.velocidade", pasta_ajustes=self.pasta, ambiente={})
        self.assertEqual(resposta, "Não consegui gravar o ajuste.")
        self.assertEqual(self.arquivo.read_text(encoding="utf-8"), "[fala\nvelocidade = =")


class TestOpcaoPorVoz(unittest.TestCase):
    def test_por_voz_exige_nome_e_rotulos(self):
        base = dict(chave="x.y", padrao=1, minimo=0, maximo=2, passo=1,
                    descricao="Descrição de teste.", por_voz=True)
        with self.assertRaises(ValueError):
            Opcao(**base)
        with self.assertRaises(ValueError):
            Opcao(**base, nome_falado="algo")
        Opcao(**base, nome_falado="algo", rotulos_voz=("menos", "mais"))
