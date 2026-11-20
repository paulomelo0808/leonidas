import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

from leonidas import configuracao
from leonidas.configuracao.leitor import PASTA_PADROES
from leonidas.voz import acordar, falar, nivel
from leonidas.voz.detector import ParametrosFala
from leonidas import cerebro
from leonidas.arquivos.navegacao import Navegacao
from leonidas.memoria.caderno import Caderno, Gravacao

BLOCO = [b"\x00\x00" * 1280]


class _VozFalsa:
    def synthesize_wav(self, texto, arquivo: wave.Wave_write, syn_config=None):
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(22050)


class TestMigracao(unittest.TestCase):
    def _com(self, **ambiente):
        """Padrões do repositório, sem ajustes do usuário, mais as variáveis dadas."""
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        config = configuracao.carregar(PASTA_PADROES, Path(temporaria.name), ambiente)
        patcher = patch("leonidas.configuracao.atual", return_value=config)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _velocidade_usada(self, **kwargs):
        usadas = []
        with patch.object(falar, "_config_sintese", side_effect=lambda v: usadas.append(v)):
            falar.sintetizar(_VozFalsa(), "oi", **kwargs)
        return usadas[0]

    def test_padroes_iguais_aos_valores_de_antes(self):
        self._com()
        self.assertEqual(self._velocidade_usada(), 1.08)
        self.assertEqual(ParametrosFala(limiar=1.0).silencio_para_parar_s, 0.9)
        self.assertEqual(nivel.calcular_limiar([]), 300.0)
        self.assertIsInstance(nivel.calcular_limiar([]), float)
        self.assertEqual(acordar.aguardar_ativacao(BLOCO, lambda a: 0.70), 0.70)
        self.assertIsNone(acordar.aguardar_ativacao(BLOCO, lambda a: 0.69))

    def test_velocidade_vem_do_config(self):
        self._com(LEONIDAS_FALA_VELOCIDADE="1.3")
        self.assertEqual(self._velocidade_usada(), 1.3)

    def test_velocidade_explicita_ganha_do_config(self):
        self._com(LEONIDAS_FALA_VELOCIDADE="1.3")
        self.assertEqual(self._velocidade_usada(velocidade=0.9), 0.9)

    def test_silencio_vem_do_config_e_o_explicito_ganha(self):
        self._com(LEONIDAS_VOZ_SILENCIO_PARA_PARAR_S="1.5")
        self.assertEqual(ParametrosFala(limiar=1.0).silencio_para_parar_s, 1.5)
        self.assertEqual(
            ParametrosFala(limiar=1.0, silencio_para_parar_s=0.3).silencio_para_parar_s, 0.3
        )

    def test_limiar_minimo_vem_do_config(self):
        self._com(LEONIDAS_VOZ_LIMIAR_MINIMO="500")
        self.assertEqual(nivel.calcular_limiar([]), 500.0)

    def test_wake_limiar_vem_do_config_e_o_explicito_ganha(self):
        self._com(LEONIDAS_VOZ_WAKE_LIMIAR="0.9")
        self.assertIsNone(acordar.aguardar_ativacao(BLOCO, lambda a: 0.8))
        self.assertEqual(acordar.aguardar_ativacao(BLOCO, lambda a: 0.6, limiar=0.5), 0.6)

    def test_espera_do_comando_vem_do_config_e_o_explicito_ganha(self):
        self._com()
        self.assertEqual(ParametrosFala(limiar=1.0).espera_s, 8.0)
        self._com(LEONIDAS_VOZ_ESPERA_COMANDO_S="12")
        self.assertEqual(ParametrosFala(limiar=1.0).espera_s, 12.0)
        self.assertEqual(ParametrosFala(limiar=1.0, espera_s=3.0).espera_s, 3.0)

    def test_cerebro_usa_timeout_e_limite_do_config(self):
        self._com(LEONIDAS_CEREBRO_TIMEOUT_S="30", LEONIDAS_CEREBRO_LIMITE_TEXTO="100")
        resultado = SimpleNamespace(stdout="ok", returncode=0, stderr="")
        with patch.object(cerebro, "ATIVO", True), \
                patch("leonidas.cerebro.shutil.which", return_value="/usr/bin/hermes"), \
                patch("leonidas.cerebro.subprocess.run", return_value=resultado) as rodar:
            self.assertEqual(cerebro.perguntar("x" * 300), "ok")
        self.assertEqual(rodar.call_args.kwargs["timeout"], 30)
        self.assertEqual(len(rodar.call_args.args[0][-1]), len("--oneshot=") + 100)

    def test_caderno_usa_a_validade_do_config(self):
        self._com(LEONIDAS_SESSAO_VALIDADE_CADERNO_S="120")
        agora = [0.0]
        caderno = Caderno(relogio=lambda: agora[0])
        caderno.registrar("leonidas", Gravacao(Path("/tmp/nota.md"), "- x"))
        agora[0] = 119
        self.assertEqual(caderno.projeto_atual(), "leonidas")
        agora[0] = 121
        self.assertIsNone(caderno.projeto_atual())

    def test_navegacao_usa_o_tempo_do_config(self):
        self._com(LEONIDAS_SESSAO_TEMPO_NAVEGACAO_S="90")
        with tempfile.TemporaryDirectory() as pasta:
            agora = [0.0]
            nav = Navegacao(relogio=lambda: agora[0])
            nav.lembrar(Path(pasta))
            agora[0] = 89
            self.assertEqual(nav.atual(), Path(pasta))
            agora[0] = 91
            self.assertIsNone(nav.atual())