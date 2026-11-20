import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas import banco, configuracao
from leonidas.aprendizado import Evento, deduzir
from leonidas.banco import correcoes
from leonidas.configuracao.leitor import PASTA_PADROES
from leonidas.falha import parece_falha
from leonidas.historico import Historico


def evento(ouvido, skill, sucesso, momento=100.0):
    return Evento(ouvido, skill, sucesso, momento)


FALHOU = evento("Abra e apace downloads.", "abrir_app", False)
FUNCIONOU = evento("Abra a pasta downloads.", "abrir_pasta", True, 120.0)


class TestFalha(unittest.TestCase):
    def test_recusas_sao_falha(self):
        for resposta in ["Não entendi.", "Não encontrei esse app.", "Não sei medir isso ainda.",
                         "Algo deu errado.", "Não entendi. Diga sim ou não."]:
            with self.subTest(resposta=resposta):
                self.assertTrue(parece_falha(resposta))

    def test_respostas_normais_nao_sao(self):
        for resposta in ["Chrome não está aberto.", "RAM em 42%", "Ok.", "Hoje você ainda não pediu nada.",
                         "Nenhum erro registrado.", ""]:
            with self.subTest(resposta=resposta):
                self.assertFalse(parece_falha(resposta))


class TestDeduzir(unittest.TestCase):
    def test_correcao_do_log_real(self):
        self.assertEqual(deduzir(FALHOU, FUNCIONOU),
                         ("abra e apace downloads", "abra a pasta downloads"))

    def test_sem_anterior_ou_com_anterior_que_funcionou(self):
        self.assertIsNone(deduzir(None, FUNCIONOU))
        self.assertIsNone(deduzir(evento("fecha o chrome", "fechar", True), FUNCIONOU))

    def test_atual_precisa_ter_funcionado_e_ter_skill(self):
        self.assertIsNone(deduzir(FALHOU, evento("Abra a pasta downloads.", "abrir_pasta", False, 120.0)))
        self.assertIsNone(deduzir(FALHOU, evento("Abra a pasta downloads.", None, True, 120.0)))

    def test_fora_da_janela(self):
        tarde = evento("Abra a pasta downloads.", "abrir_pasta", True, 161.0)
        self.assertIsNone(deduzir(FALHOU, tarde))
        self.assertIsNotNone(deduzir(FALHOU, evento("Abra a pasta downloads.", "abrir_pasta", True, 160.0)))

    def test_mesma_frase_nao_e_correcao(self):
        repetido = evento("abra e apace downloads", "abrir_pasta", True, 110.0)
        self.assertIsNone(deduzir(FALHOU, repetido))

    def test_frases_muito_diferentes(self):
        self.assertIsNone(deduzir(evento("abre o chrome", "abrir_app", False),
                                  evento("qual a memória", "status", True, 110.0)))

    def test_tamanho_das_frases(self):
        self.assertIsNone(deduzir(evento("xyz", None, False), evento("xys", "status", True, 110.0)))
        longa = "abra a pasta " + "um dois três quatro cinco seis"
        self.assertIsNone(deduzir(evento(longa + "x", "abrir_pasta", False),
                                  evento(longa, "abrir_pasta", True, 110.0)))

    def test_texto_livre_nunca_e_aprendido(self):
        for skill in ("anotar", "eco"):
            with self.subTest(skill=skill):
                self.assertIsNone(deduzir(evento("anota que teste um", skill, False),
                                          evento("anota que teste dois", skill, True, 110.0)))
                self.assertIsNone(deduzir(FALHOU, evento("Abra a pasta downloads.", skill, True, 120.0)))

    def test_pedido_que_caiu_no_hermes_conta_como_nao_reconhecido(self):
        self.assertEqual(
            deduzir(evento("Próximos erros.", None, True),
                    evento("Últimos erros.", "ultimos_erros", True, 120.0)),
            ("proximos erros", "ultimos erros"))
        self.assertEqual(
            deduzir(evento("O que pedir hoje?", None, True),
                    evento("O que pedi hoje?", "pedidos_de_hoje", True, 110.0)),
            ("o que pedir hoje", "o que pedi hoje"))

    def test_conversa_com_o_hermes_nao_ensina_nada(self):
        self.assertIsNone(deduzir(evento("como está o projeto leonidas", None, True),
                                  evento("qual a memória do computador", "status", True, 110.0)))
        self.assertIsNone(deduzir(evento("como está o projeto leonidas", None, True),
                                  evento("como está o projeto biovox", None, True, 110.0)))



class TestHistoricoAprende(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        self.agora = 1000.0
        self.con = banco.abrir(self.pasta / "leonidas.db")
        self.addCleanup(self.con.close)
        self.historico = Historico(abrir=lambda: self.con, relogio=lambda: self.agora)

    def _config(self, **ambiente):
        config = configuracao.carregar(PASTA_PADROES, self.pasta / "sem_ajustes", ambiente)
        patcher = patch("leonidas.configuracao.atual", return_value=config)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _par(self):
        self.historico.registrar("Abra e apace downloads.", "abrir_app", False, 30)
        self.agora += 10
        self.historico.registrar("Abra a pasta downloads.", "abrir_pasta", True, 700)
        self.agora += 600

    def test_so_vale_na_segunda_vez(self):
        self._config()
        self._par()
        self.assertIsNone(correcoes.buscar(self.con, "abra e apace downloads"))
        self._par()
        self.assertEqual(correcoes.buscar(self.con, "abra e apace downloads"),
                         "Abra a pasta downloads.")
        self.assertEqual(self.historico.correcoes_aprendidas(),
                         {"abra e apace downloads": "Abra a pasta downloads."})

    def test_corrigir_casa_a_frase_inteira_ignorando_maiuscula_e_acento(self):
        self._config()
        self._par()
        self._par()
        self.assertEqual(self.historico.corrigir("ABRA E APACE DOWNLOADS"), "Abra a pasta downloads.")
        self.assertIsNone(self.historico.corrigir("abra e apace"))
        self.assertIsNone(self.historico.corrigir("abra e apace downloads agora"))

    def test_corrigir_para_com_o_historico_desligado(self):
        self._config()
        self._par()
        self._par()
        self._config(LEONIDAS_SEGURANCA_RETENCAO_DIAS="0")
        self.assertIsNone(self.historico.corrigir("abra e apace downloads"))

        
    def test_dois_comandos_seguidos_que_funcionam_nao_ensinam_nada(self):
        self._config()
        self.historico.registrar("Abre a pasta Documentos.", "abrir_pasta", True, 1)
        self.agora += 5
        self.historico.registrar("Abre a pasta Downloads.", "abrir_pasta", True, 1)
        self.assertEqual(correcoes.tabela(self.con, minimo_vezes=1), {})

    def test_historico_desligado_nao_aprende(self):
        self._config(LEONIDAS_SEGURANCA_RETENCAO_DIAS="0")
        self._par()
        self._par()
        self.assertEqual(correcoes.tabela(self.con, minimo_vezes=1), {})