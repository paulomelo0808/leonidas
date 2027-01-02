import tempfile
import unittest
from pathlib import Path

from leonidas.interface import cerebro


class CerebroTeste(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name) / "vault"
        (self.raiz / "10-Projetos").mkdir(parents=True)
        (self.raiz / "10-Projetos" / "Visão.md").write_text("configurar câmera", encoding="utf-8")
        (self.raiz / "Inbox.md").write_text("ideia solta", encoding="utf-8")
        fora = Path(pasta.name) / "fora.md"
        fora.write_text("segredo", encoding="utf-8")
        (self.raiz / "atalho.md").symlink_to(fora)

    def test_lista_e_busca_sem_acentos(self):
        self.assertEqual(cerebro.listar("", self.raiz), ["10-Projetos/Visão.md", "Inbox.md"])
        self.assertEqual(cerebro.listar("camera", self.raiz), ["10-Projetos/Visão.md"])

    def test_abre_so_o_que_esta_no_vault(self):
        self.assertEqual(cerebro.abrir("Inbox.md", self.raiz), "ideia solta")
        for nome in ("../fora.md", "atalho.md", "/etc/passwd"):
            self.assertIsNone(cerebro.abrir(nome, self.raiz))

    def test_links_e_quem_aponta(self):
        (self.raiz / "Passos.md").write_text("raiz", encoding="utf-8")
        (self.raiz / "10-Projetos" / "Passos.md").write_text("projeto", encoding="utf-8")
        (self.raiz / "10-Projetos" / "Visão.md").write_text(
            "[[passos|ver]] [[Inbox#topo]] [[Nada]] `[[Código]]`", encoding="utf-8")
        links, _ = cerebro.ligacoes("10-Projetos/Visão.md", self.raiz)
        self.assertEqual(links, {
            "passos": "10-Projetos/Passos.md", "Inbox": "Inbox.md", "Nada": None})
        self.assertEqual(
            cerebro.ligacoes("Inbox.md", self.raiz)[1], ["10-Projetos/Visão.md"])
        self.assertEqual(cerebro.ligacoes("Passos.md", self.raiz)[1], [])

    def test_grafo_sem_repetir_ligacao(self):
        (self.raiz / "Inbox.md").write_text("[[Visão]] [[Inbox]]", encoding="utf-8")
        (self.raiz / "10-Projetos" / "Visão.md").write_text("[[Inbox]]", encoding="utf-8")
        self.assertEqual(
            cerebro.grafo(self.raiz), (["10-Projetos/Visão.md", "Inbox.md"], [[0, 1]]))

    def test_salvar_preserva_cabecalho_e_nao_sobrescreve(self):
        nota = self.raiz / "Inbox.md"
        nota.write_bytes(b"---\r\naliases: [caixa]\r\n---\r\nantes\r\n")
        texto, versao = cerebro.fonte("Inbox.md", self.raiz)
        self.assertEqual(texto, "antes\n")
        cerebro.salvar("Inbox.md", "depois\n", versao, self.raiz)
        self.assertEqual(nota.read_bytes(), b"---\r\naliases: [caixa]\r\n---\r\ndepois\r\n")
        with self.assertRaises(cerebro.Recusa):
            cerebro.salvar("Inbox.md", "velho", versao, self.raiz)
        self.assertIn(b"depois", nota.read_bytes())

    def test_cria_so_dentro_do_vault_e_sem_repetir(self):
        self.assertEqual(cerebro.criar("10-Projetos/Nova", self.raiz), "10-Projetos/Nova.md")
        for nome in ("10-Projetos/Nova", "../x", "/x", ".oculta", "Falta/x", "a[b]"):
            with self.assertRaises(cerebro.Recusa, msg=nome):
                cerebro.criar(nome, self.raiz)
