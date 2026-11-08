import subprocess
import unittest
from pathlib import Path

from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.janela_arquivos import (
    FOCO,
    JanelaArquivos,
    e_arquivos,
    passos,
)
from leonidas.janelas.listagem import Janela

NAUTILUS = "org.gnome.Nautilus.Org.gnome.Nautilus"
PASTA = Path("/home/paulo/Downloads")


def janela(id_janela, classe=NAUTILUS):
    return Janela(id_janela, 0, classe, "titulo")


class Sistema:
    """Janelas, comandos e pausas simulados."""

    def __init__(self, janelas=(), ativa=None):
        self.janelas = list(janelas)
        self.ativa = ativa
        self.foco_falha = False  # o wmctrl roda, mas a janela não ganha foco
        self.comandos = []
        self.pausas = []
        self.abertas = []
        self.falha_em = None  # prefixo de comando que deve falhar
        self.erro_listar = None

    def listar(self):
        if self.erro_listar:
            raise self.erro_listar
        return list(self.janelas)

    def ativo(self):
        return self.ativa

    def rodar(self, comando):
        self.comandos.append(comando)
        if comando[:3] == ["wmctrl", "-i", "-a"] and not self.foco_falha:
            self.ativa = comando[3]  # o foco passa para a janela pedida
        return not (self.falha_em and comando[: len(self.falha_em)] == self.falha_em)

    def dormir(self, segundos):
        self.pausas.append(segundos)

    def abrir_nova(self, pasta):
        self.abertas.append(pasta)

    def janela_arquivos(self):
        return JanelaArquivos(
            abrir_nova=self.abrir_nova,
            listar=self.listar,
            ativo=self.ativo,
            rodar=self.rodar,
            dormir=self.dormir,
        )


class TestPassos(unittest.TestCase):
    def test_sequencia_de_teclas(self):
        comandos = [p for p in passos("0x01", PASTA) if isinstance(p, list)]
        self.assertEqual(comandos[0], ["wmctrl", "-i", "-a", "0x01"])
        self.assertEqual(comandos[1], ["xdotool", "key", "--clearmodifiers", "ctrl+l"])
        self.assertEqual(
            comandos[2],
            ["xdotool", "type", "--clearmodifiers", "--delay", "5", "--", str(PASTA)],
        )
        self.assertEqual(comandos[-2][-1], "Delete")
        self.assertEqual(comandos[-1][-1], "Return")

    def test_so_ha_pausas_listas_e_a_conferencia_de_foco(self):
        for passo in passos("0x01", PASTA):
            self.assertIsInstance(passo, (list, float, str))
            if isinstance(passo, str):
                self.assertEqual(passo, FOCO)

    def test_o_foco_e_conferido_antes_de_digitar(self):
        sequencia = list(passos("0x01", PASTA))
        indice_foco = sequencia.index(FOCO)
        antes = [p for p in sequencia[:indice_foco] if isinstance(p, list)]
        self.assertEqual(antes, [["wmctrl", "-i", "-a", "0x01"]])

    def test_e_arquivos(self):
        self.assertTrue(e_arquivos(janela("0x1")))
        self.assertTrue(e_arquivos(janela("0x1", "nautilus.Nautilus")))
        self.assertFalse(e_arquivos(janela("0x1", "zed.dev.Zed")))


class TestIrPara(unittest.TestCase):
    def test_sem_janela_abre_uma_nova_e_passa_a_usa_la(self):
        sistema = Sistema()
        arquivos = sistema.janela_arquivos()
        original = sistema.abrir_nova

        def abrir_e_aparecer(pasta):
            original(pasta)
            sistema.janelas.append(janela("0x10"))

        arquivos._abrir_nova = abrir_e_aparecer
        arquivos.ir_para(PASTA)
        self.assertEqual(sistema.abertas, [PASTA])
        self.assertEqual(sistema.comandos, [])
        # a segunda pasta já vai para a mesma janela
        arquivos.ir_para(Path("/home/paulo/Downloads/Imagens"))
        self.assertEqual(sistema.abertas, [PASTA])
        self.assertEqual(sistema.comandos[0], ["wmctrl", "-i", "-a", "0x10"])
        self.assertIn(
            "/home/paulo/Downloads/Imagens", [c[-1] for c in sistema.comandos]
        )

    def test_reaproveita_a_janela_lembrada(self):
        sistema = Sistema(janelas=[janela("0x10"), janela("0x20")])
        arquivos = sistema.janela_arquivos()
        arquivos._id = "0x20"
        arquivos.ir_para(PASTA)
        self.assertEqual(sistema.abertas, [])
        self.assertEqual(sistema.comandos[0], ["wmctrl", "-i", "-a", "0x20"])

    def test_janela_lembrada_que_fechou_abre_nova(self):
        sistema = Sistema(janelas=[janela("0x10", "zed.dev.Zed")])
        arquivos = sistema.janela_arquivos()
        arquivos._id = "0x20"
        arquivos.ir_para(PASTA)
        self.assertEqual(sistema.abertas, [PASTA])

    def test_usa_a_janela_do_arquivos_em_foco(self):
        sistema = Sistema(janelas=[janela("0x10"), janela("0x20")], ativa="0x10")
        arquivos = sistema.janela_arquivos()
        arquivos.ir_para(PASTA)
        self.assertEqual(sistema.abertas, [])
        self.assertEqual(sistema.comandos[0], ["wmctrl", "-i", "-a", "0x10"])

    def test_foco_em_outro_programa_nao_sequestra_janela_do_arquivos(self):
        sistema = Sistema(
            janelas=[janela("0x10"), janela("0x30", "zed.dev.Zed")], ativa="0x30"
        )
        arquivos = sistema.janela_arquivos()
        arquivos.ir_para(PASTA)
        self.assertEqual(sistema.abertas, [PASTA])
        self.assertEqual(sistema.comandos, [])

    def test_sem_foco_nao_digita_nada(self):
        sistema = Sistema(janelas=[janela("0x10")], ativa="0x10")
        sistema.ativa = "0x99"  # outro programa está em foco
        sistema.foco_falha = True
        arquivos = sistema.janela_arquivos()
        arquivos._id = "0x10"
        with self.assertRaises(ErroAcao):
            arquivos.ir_para(PASTA)
        self.assertEqual(sistema.comandos, [["wmctrl", "-i", "-a", "0x10"]])

    def test_foco_que_demora_um_pouco_ainda_serve(self):
        sistema = Sistema(janelas=[janela("0x10")], ativa="0x10")
        respostas = iter(["0x99", "0x99", "0x10", "0x10"])
        arquivos = sistema.janela_arquivos()
        arquivos._ativo = lambda: next(respostas, "0x10")
        arquivos._id = "0x10"
        arquivos.ir_para(PASTA)
        self.assertEqual(sistema.comandos[-1][-1], "Return")

    def test_falha_de_comando_vira_erro_de_acao(self):
        sistema = Sistema(janelas=[janela("0x10")], ativa="0x10")
        sistema.falha_em = ["xdotool", "type"]
        with self.assertRaises(ErroAcao):
            sistema.janela_arquivos().ir_para(PASTA)

    def test_para_no_primeiro_comando_que_falha(self):
        sistema = Sistema(janelas=[janela("0x10")], ativa="0x10")
        sistema.falha_em = ["wmctrl"]
        with self.assertRaises(ErroAcao):
            sistema.janela_arquivos().ir_para(PASTA)
        self.assertEqual(len(sistema.comandos), 1)

    def test_sem_como_listar_janelas_abre_uma_nova(self):
        sistema = Sistema()
        sistema.erro_listar = FileNotFoundError("wmctrl")
        sistema.janela_arquivos().ir_para(PASTA)
        self.assertEqual(sistema.abertas, [PASTA])
        self.assertEqual(sistema.comandos, [])

    def test_janela_nova_que_nao_aparece_nao_e_erro(self):
        sistema = Sistema()
        arquivos = sistema.janela_arquivos()
        arquivos.ir_para(PASTA)
        self.assertEqual(sistema.abertas, [PASTA])
        self.assertIsNone(arquivos._id)
        self.assertEqual(len(sistema.pausas), 30)

    def test_pausas_entre_os_comandos(self):
        sistema = Sistema(janelas=[janela("0x10")], ativa="0x10")
        sistema.janela_arquivos().ir_para(PASTA)
        self.assertEqual(sistema.pausas, [0.2, 0.15, 0.1])

    def test_erro_ao_abrir_a_janela_nova_sobe(self):
        sistema = Sistema()

        def falha(pasta):
            raise ErroAcao("Não consegui abrir Downloads.")

        arquivos = sistema.janela_arquivos()
        arquivos._abrir_nova = falha
        with self.assertRaises(ErroAcao):
            arquivos.ir_para(PASTA)


if __name__ == "__main__":
    unittest.main()