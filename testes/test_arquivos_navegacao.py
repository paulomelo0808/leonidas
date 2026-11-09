import tempfile
import unittest
from pathlib import Path

from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.alvo import procurar_dentro
from leonidas.arquivos.navegacao import (
    Navegacao,
    resolver_arquivo_falado,
    resolver_pasta_falada,
)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"
        self.downloads = self.home / "Downloads"
        self.imagens = self.downloads / "Imagens"
        self.print = self.imagens / "Print"
        self.print.mkdir(parents=True)
        (self.home / ".config").mkdir()
        (self.home / ".config" / "user-dirs.dirs").write_text(
            'XDG_DOWNLOAD_DIR="$HOME/Downloads"\n'
        )


class TestNavegacao(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pasta = Path(self._tmp.name)
        self.agora = 0.0

    def _nav(self, tempo=10.0):
        return Navegacao(relogio=lambda: self.agora, tempo=tempo)

    def test_comeca_sem_pasta(self):
        self.assertIsNone(self._nav().atual())

    def test_lembra_a_pasta(self):
        nav = self._nav()
        nav.lembrar(self.pasta)
        self.assertEqual(nav.atual(), self.pasta)

    def test_esquece_depois_do_tempo(self):
        nav = self._nav(tempo=10.0)
        nav.lembrar(self.pasta)
        self.agora = 11.0
        self.assertIsNone(nav.atual())

    def test_esquece_se_a_pasta_deixou_de_existir(self):
        nav = self._nav()
        sumida = self.pasta / "sumiu"
        sumida.mkdir()
        nav.lembrar(sumida)
        sumida.rmdir()
        self.assertIsNone(nav.atual())

    def test_esquecer(self):
        nav = self._nav()
        nav.lembrar(self.pasta)
        nav.esquecer()
        self.assertIsNone(nav.atual())


class TestHistorico(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        raiz = Path(self._tmp.name)
        self.a, self.b, self.c, self.d = (raiz / n for n in "abcd")
        for pasta in (self.a, self.b, self.c, self.d):
            pasta.mkdir()
        self.agora = 0.0
        self.visitadas = []
        self.nav = Navegacao(relogio=lambda: self.agora, tempo=10.0)

    def _ir(self, pasta):
        self.visitadas.append(pasta)

    def _percorrer(self, *pastas):
        for pasta in pastas:
            self.nav.lembrar(pasta)

    def test_voltar_anda_para_tras_no_historico(self):
        self._percorrer(self.a, self.b, self.c)
        self.assertEqual(self.nav.voltar(self._ir), self.b)
        self.assertEqual(self.nav.atual(), self.b)
        self.assertEqual(self.nav.voltar(self._ir), self.a)
        self.assertIsNone(self.nav.voltar(self._ir))
        self.assertEqual(self.nav.atual(), self.a)
        self.assertEqual(self.visitadas, [self.b, self.a])

    def test_avancar_desfaz_o_voltar(self):
        self._percorrer(self.a, self.b, self.c)
        self.nav.voltar(self._ir)
        self.nav.voltar(self._ir)
        self.assertEqual(self.nav.avancar(self._ir), self.b)
        self.assertEqual(self.nav.avancar(self._ir), self.c)
        self.assertIsNone(self.nav.avancar(self._ir))

    def test_pasta_nova_depois_de_voltar_descarta_o_que_havia_para_avancar(self):
        self._percorrer(self.a, self.b, self.c)
        self.nav.voltar(self._ir)
        self.nav.lembrar(self.d)
        self.assertIsNone(self.nav.avancar(self._ir))
        self.assertEqual(self.nav.voltar(self._ir), self.b)

    def test_mesma_pasta_de_novo_nao_duplica(self):
        self._percorrer(self.a, self.b, self.b)
        self.assertEqual(self.nav.voltar(self._ir), self.a)
        self.assertIsNone(self.nav.voltar(self._ir))

    def test_voltar_pula_pasta_que_sumiu(self):
        self._percorrer(self.a, self.b, self.c)
        self.b.rmdir()
        self.assertEqual(self.nav.voltar(self._ir), self.a)

    def test_falha_ao_ir_nao_muda_o_historico(self):
        self._percorrer(self.a, self.b)

        def falha(pasta):
            raise ErroAcao("falhou")

        with self.assertRaises(ErroAcao):
            self.nav.voltar(falha)
        self.assertEqual(self.nav.atual(), self.b)
        self.assertEqual(self.nav.voltar(self._ir), self.a)

    def test_sem_historico_nao_ha_para_onde_voltar_nem_avancar(self):
        self.assertIsNone(self.nav.voltar(self._ir))
        self.assertIsNone(self.nav.avancar(self._ir))
        self.assertEqual(self.visitadas, [])

    def test_esquece_o_historico_depois_do_tempo(self):
        self._percorrer(self.a, self.b)
        self.agora = 11.0
        self.assertIsNone(self.nav.voltar(self._ir))
        self.assertIsNone(self.nav.atual())

    def test_voltar_renova_o_tempo(self):
        self._percorrer(self.a, self.b, self.c)
        self.agora = 8.0
        self.nav.voltar(self._ir)
        self.agora = 15.0  # 7 s depois do voltar, ainda dentro do prazo
        self.assertEqual(self.nav.atual(), self.b)

    def test_historico_tem_limite(self):
        raiz = Path(self._tmp.name)
        for i in range(60):
            pasta = raiz / f"p{i}"
            pasta.mkdir()
            self.nav.lembrar(pasta)
        passos = 0
        while self.nav.voltar(self._ir) is not None:
            passos += 1
        self.assertEqual(passos, 49)
        

class TestProcurarDentro(Base):
    def test_acha_filho_direto(self):
        self.assertEqual(procurar_dentro("imagens", self.downloads, self.home), (self.imagens,))

    def test_acha_neto(self):
        self.assertEqual(procurar_dentro("print", self.downloads, self.home), (self.print,))

    def test_nao_acha_mais_fundo_que_dois_niveis(self):
        (self.print / "a" / "b").mkdir(parents=True)
        self.assertEqual(procurar_dentro("b", self.downloads, self.home), ())

    def test_fica_so_com_o_nivel_mais_raso(self):
        (self.downloads / "Print").mkdir()
        self.assertEqual(
            procurar_dentro("print", self.downloads, self.home),
            (self.downloads / "Print",),
        )

    def test_empate_no_mesmo_nivel_devolve_todos(self):
        (self.downloads / "A" / "x").mkdir(parents=True)
        (self.downloads / "B" / "x").mkdir(parents=True)
        achados = procurar_dentro("x", self.downloads, self.home)
        self.assertEqual(
            achados, (self.downloads / "A" / "x", self.downloads / "B" / "x")
        )

    def test_filtra_arquivo_e_pasta(self):
        (self.downloads / "foto.png").write_text("x")
        self.assertEqual(procurar_dentro("foto", self.downloads, self.home, quer_pasta=True), ())
        self.assertEqual(
            procurar_dentro("foto", self.downloads, self.home, quer_pasta=False),
            (self.downloads / "foto.png",),
        )


class TestCaminhoFalado(Base):
    def test_caminho_com_barra(self):
        self.assertEqual(
            resolver_pasta_falada("downloads barra imagens barra print", self.home),
            (self.print,),
        )

    def test_caminho_sem_barra_vira_segmentos(self):
        self.assertEqual(
            resolver_pasta_falada("downloads imagens print", self.home),
            (self.print,),
        )

    def test_nome_com_espacos_tem_prioridade_sobre_o_caminho(self):
        junto = self.home / "Downloads Imagens"
        junto.mkdir()
        self.assertEqual(
            resolver_pasta_falada("downloads imagens", self.home), (junto,)
        )

    def test_barra_no_comeco_ou_repetida_e_ignorada(self):
        self.assertEqual(
            resolver_pasta_falada("barra downloads barra barra imagens", self.home),
            (self.imagens,),
        )

    def test_caminho_inexistente(self):
        self.assertEqual(
            resolver_pasta_falada("downloads barra fantasma", self.home), ()
        )

    def test_vazio(self):
        self.assertEqual(resolver_pasta_falada("  ", self.home), ())
        self.assertEqual(resolver_pasta_falada("barra", self.home), ())

    def test_comeca_dentro_da_pasta_atual(self):
        self.assertEqual(
            resolver_pasta_falada("imagens", self.home, atual=self.downloads),
            (self.imagens,),
        )

    def test_cai_para_a_busca_geral_se_nao_ha_dentro_da_atual(self):
        self.assertEqual(
            resolver_pasta_falada("downloads", self.home, atual=self.print),
            (self.downloads,),
        )

    def test_pasta_atual_tem_prioridade_sobre_a_pasta_padrao(self):
        (self.home / "Imagens").mkdir()
        (self.home / ".config" / "user-dirs.dirs").write_text(
            'XDG_DOWNLOAD_DIR="$HOME/Downloads"\nXDG_PICTURES_DIR="$HOME/Imagens"\n'
        )
        self.assertEqual(
            resolver_pasta_falada("imagens", self.home, atual=self.downloads),
            (self.imagens,),
        )
        self.assertEqual(
            resolver_pasta_falada("imagens", self.home), (self.home / "Imagens",)
        )

    def test_mesmo_nome_dentro_dele_mesmo(self):
        topo = self.home / "leonidas"
        fundo = topo / "leonidas"
        fundo.mkdir(parents=True)
        self.assertEqual(
            resolver_pasta_falada("leonidas barra leonidas", self.home), (fundo,)
        )
        self.assertEqual(
            resolver_pasta_falada("leonidas", self.home, atual=topo), (fundo,)
        )

    def test_o_resto_do_caminho_resolve_a_ambiguidade_do_comeco(self):
        (self.home / "A" / "x" / "fim").mkdir(parents=True)
        (self.home / "B" / "x").mkdir(parents=True)
        self.assertEqual(
            resolver_pasta_falada("x barra fim", self.home),
            (self.home / "A" / "x" / "fim",),
        )

    def test_caminho_que_continua_ambiguo_devolve_todos(self):
        (self.home / "A" / "x" / "fim").mkdir(parents=True)
        (self.home / "B" / "x" / "fim").mkdir(parents=True)
        self.assertEqual(
            resolver_pasta_falada("x barra fim", self.home),
            (self.home / "A" / "x" / "fim", self.home / "B" / "x" / "fim"),
        )


class TestArquivoFalado(Base):
    def setUp(self):
        super().setUp()
        self.foto = self.imagens / "foto.png"
        self.foto.write_text("x")

    def test_arquivo_na_pasta_atual(self):
        self.assertEqual(
            resolver_arquivo_falado("foto", self.home, atual=self.imagens), (self.foto,)
        )

    def test_arquivo_em_qualquer_lugar_sem_pasta_atual(self):
        self.assertEqual(resolver_arquivo_falado("foto", self.home), (self.foto,))

    def test_arquivo_com_caminho(self):
        self.assertEqual(
            resolver_arquivo_falado("downloads barra imagens barra foto", self.home),
            (self.foto,),
        )

    def test_caminho_de_arquivo_com_pasta_inexistente(self):
        self.assertEqual(
            resolver_arquivo_falado("downloads barra fantasma barra foto", self.home), ()
        )

    def test_arquivo_com_caminho_de_inicio_repetido(self):
        (self.home / "A" / "docs").mkdir(parents=True)
        (self.home / "B" / "docs").mkdir(parents=True)
        arquivo = self.home / "B" / "docs" / "nota.txt"
        arquivo.write_text("x")
        self.assertEqual(
            resolver_arquivo_falado("docs barra nota", self.home), (arquivo,)
        )

    def test_pasta_atual_desempata_nome_repetido(self):
        outro = self.home / "Outra"
        outro.mkdir()
        (outro / "foto.png").write_text("y")
        self.assertEqual(len(resolver_arquivo_falado("foto", self.home)), 2)
        self.assertEqual(
            resolver_arquivo_falado("foto", self.home, atual=self.imagens), (self.foto,)
        )


if __name__ == "__main__":
    unittest.main()