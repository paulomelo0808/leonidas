import tempfile
import unittest
from pathlib import Path

from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.atalhos import Atalhos


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name).resolve()
        self.home = self.raiz / "home"
        self.leo = self.home / "Trabalho" / "Leonidas"
        self.fotos = self.home / "Fotos"
        self.leo.mkdir(parents=True)
        self.fotos.mkdir()
        self.arquivo = self.raiz / "config" / "atalhos.json"
        self.atalhos = Atalhos(lambda: self.arquivo)


class TestDefinirEResolver(Base):
    def test_ignora_maiuscula_acento_e_espaco(self):
        self.assertIsNone(self.atalhos.definir("Meus Projetos", self.leo, self.home))
        for falado in ("meus projetos", "Meus Projetos", "meusprojetos", "MEUS  PROJETOS"):
            with self.subTest(falado=falado):
                self.assertEqual(self.atalhos.resolver(falado, self.home), self.leo)

    def test_fica_salvo_no_disco(self):
        self.atalhos.definir("projetos", self.leo, self.home)
        outro = Atalhos(lambda: self.arquivo)
        self.assertEqual(outro.resolver("projetos", self.home), self.leo)

    def test_sem_atalho(self):
        self.assertIsNone(self.atalhos.resolver("projetos", self.home))

    def test_redefinir_devolve_a_pasta_anterior(self):
        self.atalhos.definir("projetos", self.leo, self.home)
        self.assertEqual(self.atalhos.definir("projetos", self.fotos, self.home), self.leo)
        self.assertEqual(self.atalhos.resolver("projetos", self.home), self.fotos)

    def test_recusa_nomes_que_ja_significam_outra_coisa(self):
        for apelido in ("aqui", "pasta acima", "atual", "home", "pessoal", "pasta pessoal"):
            with self.subTest(apelido=apelido):
                with self.assertRaises(ErroAcao):
                    self.atalhos.definir(apelido, self.leo, self.home)

    def test_recusa_nome_de_pasta_do_sistema(self):
        (self.home / ".config").mkdir()
        (self.home / ".config" / "user-dirs.dirs").write_text('XDG_DOWNLOAD_DIR="$HOME/Downloads"\n')
        (self.home / "Downloads").mkdir()
        with self.assertRaises(ErroAcao):
            self.atalhos.definir("Downloads", self.leo, self.home)

    def test_nomes_invalidos(self):
        for apelido in ("", "   ", "x" * 41):
            with self.subTest(apelido=apelido):
                with self.assertRaises(ErroAcao):
                    self.atalhos.definir(apelido, self.leo, self.home)

    def test_so_pastas_da_home(self):
        fora = self.raiz / "fora"
        fora.mkdir()
        arquivo = self.home / "nota.txt"
        arquivo.write_text("x")
        for caminho in (fora, arquivo, self.home / "naoexiste"):
            with self.subTest(caminho=caminho.name):
                with self.assertRaises(ErroAcao):
                    self.atalhos.definir("destino", caminho, self.home)


class TestRemoverEListar(Base):
    def test_remover(self):
        self.atalhos.definir("Meus Projetos", self.leo, self.home)
        self.assertEqual(self.atalhos.remover("meus projetos"), "Meus Projetos")
        self.assertIsNone(self.atalhos.resolver("meus projetos", self.home))
        self.assertIsNone(self.atalhos.remover("meus projetos"))

    def test_listar_em_ordem_alfabetica(self):
        self.atalhos.definir("zeta", self.fotos, self.home)
        self.atalhos.definir("Alfa", self.leo, self.home)
        self.assertEqual(
            self.atalhos.listar(self.home), [("Alfa", self.leo), ("zeta", self.fotos)]
        )

    def test_pasta_que_sumiu_nao_resolve_nem_aparece(self):
        self.atalhos.definir("projetos", self.leo, self.home)
        self.leo.rmdir()
        self.assertIsNone(self.atalhos.resolver("projetos", self.home))
        self.assertEqual(self.atalhos.listar(self.home), [])

    def test_arquivo_corrompido_e_ignorado(self):
        self.arquivo.parent.mkdir(parents=True)
        self.arquivo.write_text("isto nao e json")
        self.assertIsNone(self.atalhos.resolver("projetos", self.home))
        self.atalhos.definir("projetos", self.leo, self.home)
        self.assertEqual(self.atalhos.resolver("projetos", self.home), self.leo)

    def test_falha_ao_gravar(self):
        (self.raiz / "arquivo_comum").write_text("x")
        ruim = Atalhos(lambda: self.raiz / "arquivo_comum" / "a.json")
        with self.assertRaises(ErroAcao):
            ruim.definir("projetos", self.leo, self.home)