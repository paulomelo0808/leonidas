import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from leonidas.arquivos import lixeira
from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.lixeira import ItemLixeira


class Falso:
    """Substitui subprocess.run: guarda as chamadas e devolve o que mandarem."""

    def __init__(self, saida="", codigo=0, erro=None):
        self.saida, self.codigo, self.erro = saida, codigo, erro
        self.chamadas = []

    def __call__(self, comando, **opcoes):
        self.chamadas.append((comando, opcoes))
        if self.erro:
            raise self.erro
        return SimpleNamespace(returncode=self.codigo, stdout=self.saida, stderr="")


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        self.home = self.raiz / "home"
        self.home.mkdir()

    def linha(self, nome, original, data):
        return (
            f"{nome}\t10\t(regular)\t"
            f"trash::orig-path={original} trash::deletion-date={data}"
        )

    def lista(self):
        h = self.home
        return "\n".join(
            [
                self.linha("2026-09-22 01-09-24.mkv", f"{h}/2026-09-22 01-09-24.mkv", "2026-10-22T21:55:53"),
                self.linha("leo.ino", f"{h}/leo-robo/leo.ino", "2026-11-11T13:50:55"),
                self.linha("Kooha-1.mp4", f"{h}/V\\xc3\\xaddeos/Kooha/Kooha-1.mp4", "2026-09-24T23:31:04"),
                self.linha("\\mnt\\wdc\\.Trash-1000\\files\\Inbox.md", "/mnt/wdc/Leonidas/Inbox.md", "2026-09-30T22:27:27"),
                self.linha("leo_lixo.txt", f"{h}/leo_lixo.txt", "2026-11-05T22:38:33"),
            ]
        )


class TestListar(Base):
    def test_so_itens_da_home_do_mais_novo_ao_mais_antigo(self):
        itens = lixeira.listar(self.home, Falso(self.lista()))
        self.assertEqual(
            [i.nome for i in itens],
            ["leo.ino", "leo_lixo.txt", "2026-09-22 01-09-24.mkv", "Kooha-1.mp4"],
        )

    def test_caminho_com_espaco_e_acento(self):
        itens = {i.nome: i for i in lixeira.listar(self.home, Falso(self.lista()))}
        self.assertEqual(
            itens["2026-09-22 01-09-24.mkv"].original,
            self.home / "2026-09-22 01-09-24.mkv",
        )
        self.assertEqual(
            itens["Kooha-1.mp4"].original,
            self.home / "Vídeos" / "Kooha" / "Kooha-1.mp4",
        )

    def test_pergunta_ao_gio_pela_lixeira(self):
        falso = Falso(self.lista())
        lixeira.listar(self.home, falso)
        comando, _ = falso.chamadas[0]
        self.assertEqual(comando[:2], ["gio", "list"])
        self.assertEqual(comando[-1], "trash:///")

    def test_lixeira_vazia(self):
        self.assertEqual(lixeira.listar(self.home, Falso("")), [])
        self.assertIsNone(lixeira.ultimo(self.home, Falso("")))

    def test_ultimo(self):
        self.assertEqual(lixeira.ultimo(self.home, Falso(self.lista())).nome, "leo.ino")

    def test_contar_inclui_outros_discos(self):
        self.assertEqual(lixeira.contar(Falso(self.lista())), 5)

    def test_falha_do_gio(self):
        with self.assertRaises(ErroAcao):
            lixeira.listar(self.home, Falso(codigo=1))

    def test_gio_ausente(self):
        with self.assertRaises(ErroAcao):
            lixeira.listar(self.home, Falso(erro=FileNotFoundError()))


class TestRecuperar(Base):
    def item(self, nome="leo.ino", pasta="leo-robo"):
        return ItemLixeira(nome, self.home / pasta / nome, "2026-11-11T13:50:55")

    def test_chama_gio_restore(self):
        falso = Falso()
        item = self.item()
        self.assertEqual(lixeira.recuperar(item, self.home, falso), item.original)
        self.assertEqual(
            falso.chamadas[0][0],
            ["gio", "trash", "--restore", "--", "trash:///leo.ino"],
        )

    def test_nome_com_espaco_e_acento_vai_escapado(self):
        falso = Falso()
        item = self.item("Relatório final.txt", "Documentos")
        lixeira.recuperar(item, self.home, falso)
        self.assertEqual(falso.chamadas[0][0][-1], "trash:///Relat%C3%B3rio%20final.txt")

    def test_nao_sobrescreve(self):
        item = self.item()
        item.original.parent.mkdir()
        item.original.write_text("novo")
        falso = Falso()
        with self.assertRaises(ErroAcao):
            lixeira.recuperar(item, self.home, falso)
        self.assertEqual(falso.chamadas, [])

    def test_fora_da_home(self):
        item = ItemLixeira("x.txt", self.raiz / "fora" / "x.txt", "2026-11-11T13:50:55")
        falso = Falso()
        with self.assertRaises(ErroAcao):
            lixeira.recuperar(item, self.home, falso)
        self.assertEqual(falso.chamadas, [])

    def test_falha_do_gio(self):
        with self.assertRaises(ErroAcao):
            lixeira.recuperar(self.item(), self.home, Falso(codigo=1))


class TestEsvaziarEAbrir(Base):
    def test_esvaziar(self):
        falso = Falso()
        lixeira.esvaziar(falso)
        self.assertEqual(falso.chamadas[0][0], ["gio", "trash", "--empty"])

    def test_esvaziar_com_tempo_esgotado(self):
        with self.assertRaises(ErroAcao):
            lixeira.esvaziar(Falso(erro=subprocess.TimeoutExpired("gio", 30)))

    def test_abrir_em_scope_proprio(self):
        falso = Falso()
        lixeira.abrir(falso)
        comando, opcoes = falso.chamadas[0]
        self.assertEqual(comando[0], "systemd-run")
        self.assertEqual(comando[-3:], ["gio", "open", "trash:///"])
        self.assertTrue(opcoes["start_new_session"])

    def test_abrir_falha(self):
        with self.assertRaises(ErroAcao):
            lixeira.abrir(Falso(codigo=1))
