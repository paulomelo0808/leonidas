import struct
import unittest
from types import SimpleNamespace

from leonidas.voz.transcrever import Transcritor, pcm_para_vetor, repete_a_dica

DICA = "Abra, feche, maximize, minimize, restaure: Chrome, Spotify, Zed."


class TestPcm(unittest.TestCase):
    def test_converte_para_float(self):
        vetor = pcm_para_vetor(struct.pack("<3h", 0, 16384, -32768))
        self.assertEqual(vetor.tolist(), [0.0, 0.5, -1.0])

    def test_ignora_byte_sobrando(self):
        self.assertEqual(len(pcm_para_vetor(struct.pack("<2h", 1, 2) + b"\x01")), 2)


class TestRepeteADica(unittest.TestCase):
    def test_trecho_da_dica_e_eco(self):
        self.assertTrue(repete_a_dica("Abra, feche, maximize.", DICA))

    def test_comando_real_nao_e_eco(self):
        self.assertFalse(repete_a_dica("Feche o Spotify.", DICA))

    def test_palavra_isolada_nao_e_eco(self):
        self.assertFalse(repete_a_dica("Chrome", DICA))

    def test_respeita_o_limite_de_palavra(self):
        self.assertFalse(repete_a_dica("e chrome", DICA))


class ModeloFalso:
    def __init__(self, textos):
        self.textos = textos
        self.chamadas = []

    def transcribe(self, audio, language, initial_prompt, beam_size=None):
        self.chamadas.append((len(audio), language, initial_prompt))
        return [SimpleNamespace(text=t) for t in self.textos], None


PCM = struct.pack("<4h", 100, -100, 100, -100)


class TestTranscritor(unittest.TestCase):
    def test_junta_os_segmentos_e_passa_a_dica(self):
        modelo = ModeloFalso([" Abra o Chrome ", " e mostre a memória. "])
        texto = Transcritor(carregar=lambda nome: modelo).transcrever(PCM, DICA)
        self.assertEqual(texto, "Abra o Chrome e mostre a memória.")
        self.assertEqual(modelo.chamadas, [(4, "pt", DICA)])

    def test_carrega_o_modelo_uma_vez(self):
        carregados = []

        def carregar(nome):
            carregados.append(nome)
            return ModeloFalso(["oi"])

        transcritor = Transcritor(carregar=carregar)
        transcritor.transcrever(PCM)
        transcritor.transcrever(PCM)
        self.assertEqual(carregados, ["medium"])

    def test_audio_vazio_nao_carrega_o_modelo(self):
        def carregar(nome):
            raise AssertionError("não deveria carregar")

        self.assertEqual(Transcritor(carregar=carregar).transcrever(b"", DICA), "")

    def test_descarta_eco_da_dica(self):
        modelo = ModeloFalso(["Abra, feche, maximize."])
        texto = Transcritor(carregar=lambda nome: modelo).transcrever(PCM, DICA)
        self.assertEqual(texto, "")
