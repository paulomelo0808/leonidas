import json
import shutil
import tempfile
import unittest
from pathlib import Path

from leonidas.arquivos.navegacao import Navegacao
from leonidas.banco import abrir, armazem as armazens
from leonidas.banco.armazem import Armazem
from leonidas.memoria.caderno import Caderno, Gravacao


class ArmazemFalso:
    def __init__(self):
        self.dados, self.validades = {}, {}

    def ler(self, chave):
        return self.dados.get(chave)

    def gravar(self, chave, valor, validade_s=None):
        self.dados[chave] = json.loads(json.dumps(valor))
        self.validades[chave] = validade_s

    def apagar(self, chave):
        self.dados.pop(chave, None)
        self.validades.pop(chave, None)


class Relogios:
    """O de parede continua depois de um reinício; o monotônico recomeça do zero."""

    def __init__(self):
        self.parede = 1_000_000.0
        self.mono = 50.0

    def avancar(self, segundos):
        self.parede += segundos
        self.mono += segundos

    def reiniciar(self, depois_s):
        self.parede += depois_s
        self.mono = 7.0


class Base(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        self.r = Relogios()
        self.falso = ArmazemFalso()
        self.addCleanup(armazens.usar, None)
        armazens.usar(None)

    def caderno(self, armazem=None):
        return Caderno(relogio=lambda: self.r.mono, epoca=lambda: self.r.parede,
                       armazem=armazem or self.falso)

    def navegacao(self, armazem=None):
        return Navegacao(relogio=lambda: self.r.mono, epoca=lambda: self.r.parede,
                         armazem=armazem or self.falso)


class TestCaderno(Base):
    GRAVACAO = Gravacao(Path("/tmp/nota.md"), "- decisão")

    def test_registrar_guarda_com_validade(self):
        self.caderno().registrar("leonidas", self.GRAVACAO)
        self.assertEqual(self.falso.validades["caderno.projeto"], 1800)
        self.assertEqual(self.falso.dados["caderno.ultima"],
                         {"caminho": "/tmp/nota.md", "linha": "- decisão"})

    def test_reinicio_recupera_projeto_e_ultima(self):
        self.caderno().registrar("leonidas", self.GRAVACAO)
        self.r.reiniciar(60)
        novo = self.caderno()
        self.assertEqual(novo.projeto_atual(), "leonidas")
        self.assertEqual(novo.ultima(), self.GRAVACAO)

    def test_reinicio_respeita_o_resto_da_validade(self):
        self.caderno().registrar("leonidas", self.GRAVACAO)
        self.r.reiniciar(1000)
        novo = self.caderno()
        self.assertEqual(novo.projeto_atual(), "leonidas")
        self.r.avancar(801)  # 1801 s desde a anotação
        self.assertIsNone(novo.projeto_atual())

    def test_reinicio_depois_da_validade(self):
        self.caderno().registrar("leonidas", self.GRAVACAO)
        self.r.reiniciar(1801)
        self.assertIsNone(self.caderno().projeto_atual())

    def test_registrar_sem_projeto_mantem_o_guardado(self):
        caderno = self.caderno()
        caderno.registrar("leonidas", self.GRAVACAO)
        caderno.registrar(None, Gravacao(Path("/tmp/outra.md"), "- x"))
        self.assertEqual(self.falso.dados["caderno.projeto"]["projeto"], "leonidas")
        self.assertEqual(self.falso.dados["caderno.ultima"]["caminho"], "/tmp/outra.md")

    def test_esquecer_ultima_apaga_do_armazem(self):
        caderno = self.caderno()
        caderno.registrar("leonidas", self.GRAVACAO)
        caderno.esquecer_ultima()
        self.assertNotIn("caderno.ultima", self.falso.dados)
        self.r.reiniciar(5)
        self.assertIsNone(self.caderno().ultima())

    def test_dados_corrompidos_sao_ignorados(self):
        self.falso.dados["caderno.projeto"] = {"projeto": 5, "desde": "x"}
        self.falso.dados["caderno.ultima"] = {"caminho": 1}
        novo = self.caderno()
        self.assertIsNone(novo.projeto_atual())
        self.assertIsNone(novo.ultima())

    def test_usa_o_armazem_padrao_instalado(self):
        armazens.usar(self.falso)
        Caderno(relogio=lambda: self.r.mono, epoca=lambda: self.r.parede) \
            .registrar("leonidas", self.GRAVACAO)
        self.assertIn("caderno.projeto", self.falso.dados)

    def test_sem_armazem_funciona_como_antes(self):
        caderno = Caderno(relogio=lambda: self.r.mono)
        caderno.registrar("leonidas", self.GRAVACAO)
        self.assertEqual(caderno.projeto_atual(), "leonidas")


class TestNavegacao(Base):
    def setUp(self):
        super().setUp()
        self.a, self.b, self.c = (self.pasta / nome for nome in "abc")
        for pasta in (self.a, self.b, self.c):
            pasta.mkdir()

    def test_lembrar_guarda_historico_e_validade(self):
        nav = self.navegacao()
        nav.lembrar(self.a)
        nav.lembrar(self.b)
        self.assertEqual(self.falso.dados["navegacao.historico"],
                         {"historico": [str(self.a), str(self.b)], "indice": 1,
                          "desde": self.r.parede})
        self.assertEqual(self.falso.validades["navegacao.historico"], 600)

    def test_reinicio_recupera_e_ainda_deixa_voltar(self):
        nav = self.navegacao()
        nav.lembrar(self.a)
        nav.lembrar(self.b)
        self.r.reiniciar(30)
        novo = self.navegacao()
        self.assertEqual(novo.atual(), self.b)
        self.assertEqual(novo.voltar(lambda pasta: None), self.a)

    def test_voltar_persiste_o_indice(self):
        nav = self.navegacao()
        nav.lembrar(self.a)
        nav.lembrar(self.b)
        nav.voltar(lambda pasta: None)
        self.r.reiniciar(10)
        self.assertEqual(self.navegacao().atual(), self.a)

    def test_expira_depois_do_tempo(self):
        self.navegacao().lembrar(self.a)
        self.r.reiniciar(601)
        self.assertIsNone(self.navegacao().atual())

    def test_pasta_que_sumiu_e_esquecida(self):
        nav = self.navegacao()
        nav.lembrar(self.a)
        nav.lembrar(self.b)
        shutil.rmtree(self.b)
        self.r.reiniciar(5)
        self.assertIsNone(self.navegacao().atual())

    def test_esquecer_apaga_do_armazem(self):
        nav = self.navegacao()
        nav.lembrar(self.a)
        nav.esquecer()

    def test_dados_corrompidos_sao_ignorados(self):
        for lixo in ({"historico": "x"}, {"historico": [str(self.a)], "indice": 5, "desde": 0},
                     "texto", None):
            with self.subTest(lixo=lixo):
                self.falso.dados["navegacao.historico"] = lixo
                self.assertIsNone(self.navegacao().atual())


class TestComBanco(Base):
    def setUp(self):
        super().setUp()
        self.con = abrir(self.pasta / "leonidas.db")
        self.addCleanup(self.con.close)
        self.armazem = Armazem(abrir=lambda: self.con, relogio=lambda: self.r.parede)

    def test_caderno_sobrevive_ao_reinicio_e_vence_no_banco(self):
        gravacao = Gravacao(Path("/tmp/nota.md"), "- x")
        self.caderno(self.armazem).registrar("leonidas", gravacao)
        self.r.reiniciar(100)
        novo = self.caderno(self.armazem)
        self.assertEqual((novo.projeto_atual(), novo.ultima()), ("leonidas", gravacao))
        self.r.reiniciar(1801)
        depois = self.caderno(self.armazem)
        self.assertEqual((depois.projeto_atual(), depois.ultima()), (None, None))

    def test_navegacao_sobrevive_ao_reinicio(self):
        pasta = self.pasta / "docs"
        pasta.mkdir()
        self.navegacao(self.armazem).lembrar(pasta)
        self.r.reiniciar(120)
        self.assertEqual(self.navegacao(self.armazem).atual(), pasta)
        self.r.reiniciar(601)
        self.assertIsNone(self.navegacao(self.armazem).atual())