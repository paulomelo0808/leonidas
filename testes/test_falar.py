import io
import subprocess
import unittest
import wave
from pathlib import Path
from unittest import mock

from leonidas.voz import falar
from leonidas import configuracao


class VozFalsa:
    def __init__(self):
        self.syn_config = None

    def synthesize_wav(self, texto, wav_file, syn_config=None):
        self.syn_config = syn_config
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(22050)
        wav_file.writeframes(b"\x00\x00" * 100)


class TestSintetizar(unittest.TestCase):
    def test_devolve_wav_valido(self):
        dados = falar.sintetizar(VozFalsa(), "olá")
        with wave.open(io.BytesIO(dados)) as arquivo:
            self.assertEqual(arquivo.getframerate(), 22050)
            self.assertEqual(arquivo.getnframes(), 100)

    def test_envia_a_velocidade_padrao_ao_piper(self):
        voz = VozFalsa()
        falar.sintetizar(voz, "olá")
        self.assertEqual(voz.syn_config.length_scale, configuracao.atual().valor("fala.velocidade"))

    def test_aceita_outra_velocidade(self):
        voz = VozFalsa()
        falar.sintetizar(voz, "olá", velocidade=1.2)
        self.assertEqual(voz.syn_config.length_scale, 1.2)

    def test_modelo_padrao_e_a_cadu(self):
        self.assertEqual(falar.MODELO.name, "pt_BR-cadu-medium.onnx")


def _resultado(codigo=0, erro=b""):
    return subprocess.CompletedProcess(args=[], returncode=codigo, stdout=b"", stderr=erro)


@mock.patch("leonidas.voz.falar.subprocess.run")
class TestTocar(unittest.TestCase):
    def test_envia_o_wav_ao_aplay(self, run):
        run.return_value = _resultado()
        self.assertTrue(falar.tocar(b"RIFF"))
        self.assertEqual(run.call_args.args[0], ["aplay", "-q"])
        self.assertEqual(run.call_args.kwargs["input"], b"RIFF")

    def test_codigo_de_erro_devolve_false(self, run):
        run.return_value = _resultado(1, b"sem placa de som")
        self.assertFalse(falar.tocar(b"RIFF"))

    def test_aplay_ausente_devolve_false(self, run):
        run.side_effect = FileNotFoundError("aplay")
        self.assertFalse(falar.tocar(b"RIFF"))

    def test_timeout_devolve_false(self, run):
        run.side_effect = subprocess.TimeoutExpired("aplay", 1)
        self.assertFalse(falar.tocar(b"RIFF"))


class TestFalador(unittest.TestCase):
    def test_carrega_a_voz_uma_so_vez(self):
        carregar = mock.Mock(return_value=VozFalsa())
        with mock.patch("leonidas.voz.falar.tocar", return_value=True) as tocar:
            falador = falar.Falador(Path("/x.onnx"), carregar=carregar)
            self.assertTrue(falador.falar("um"))
            self.assertTrue(falador.falar("dois"))
        carregar.assert_called_once_with(Path("/x.onnx"))
        self.assertEqual(tocar.call_count, 2)

    def test_texto_vazio_nao_carrega_nem_toca(self):
        carregar = mock.Mock()
        with mock.patch("leonidas.voz.falar.tocar") as tocar:
            self.assertFalse(falar.Falador(carregar=carregar).falar("   "))
        carregar.assert_not_called()
        tocar.assert_not_called()

    def test_falha_ao_carregar_devolve_false(self):
        carregar = mock.Mock(side_effect=OSError("sem modelo"))
        self.assertFalse(falar.Falador(carregar=carregar).falar("olá"))
