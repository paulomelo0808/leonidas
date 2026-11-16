import subprocess
import unittest
from types import SimpleNamespace

from leonidas.arquivos import area
from leonidas.arquivos.acoes import ErroAcao


class Falso:
    def __init__(self, codigo=0, erro=None):
        self.codigo, self.erro = codigo, erro
        self.chamadas = []

    def __call__(self, comando, **opcoes):
        self.chamadas.append((comando, opcoes))
        if self.erro:
            raise self.erro
        return SimpleNamespace(returncode=self.codigo)


def _com(*nomes):
    return lambda nome: f"/usr/bin/{nome}" if nome in nomes else None


class TestCopiarTexto(unittest.TestCase):
    def test_xclip_recebe_o_texto_na_entrada(self):
        rodar = Falso()
        area.copiar_texto("/home/u/Vídeos", rodar, _com("xclip"), {})
        comando, opcoes = rodar.chamadas[0]
        self.assertEqual(comando, ["xclip", "-selection", "clipboard"])
        self.assertEqual(opcoes["input"], "/home/u/Vídeos".encode())
        self.assertIs(opcoes["stdout"], subprocess.DEVNULL)
        self.assertIs(opcoes["stderr"], subprocess.DEVNULL)

    def test_fora_do_wayland_prefere_xclip(self):
        rodar = Falso()
        area.copiar_texto("x", rodar, _com("xclip", "wl-copy"), {})
        self.assertEqual(rodar.chamadas[0][0][0], "xclip")

    def test_no_wayland_prefere_wl_copy(self):
        rodar = Falso()
        area.copiar_texto("x", rodar, _com("xclip", "wl-copy"), {"WAYLAND_DISPLAY": "wayland-0"})
        self.assertEqual(rodar.chamadas[0][0], ["wl-copy"])

    def test_cai_para_xsel(self):
        rodar = Falso()
        area.copiar_texto("x", rodar, _com("xsel"), {})
        self.assertEqual(rodar.chamadas[0][0], ["xsel", "--clipboard", "--input"])

    def test_sem_nenhuma_ferramenta(self):
        rodar = Falso()
        with self.assertRaises(ErroAcao) as ctx:
            area.copiar_texto("x", rodar, _com(), {})
        self.assertIn("xclip", str(ctx.exception))
        self.assertEqual(rodar.chamadas, [])

    def test_falha_e_tempo_esgotado(self):
        falhas = (
            Falso(codigo=1),
            Falso(erro=subprocess.TimeoutExpired("xclip", 5)),
            Falso(erro=OSError()),
        )
        for rodar in falhas:
            with self.subTest(codigo=rodar.codigo, erro=rodar.erro):
                with self.assertRaises(ErroAcao):
                    area.copiar_texto("x", rodar, _com("xclip"), {})
