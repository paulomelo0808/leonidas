import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from leonidas import configuracao
from leonidas.configuracao.leitor import PASTA_PADROES
from leonidas.voz import acordar, falar, nivel
from leonidas.voz.detector import ParametrosFala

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