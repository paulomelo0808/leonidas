import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.navegacao import Navegacao
from leonidas.confirmacao import Gerente
from leonidas.skills import arquivos as skill_arquivos


class _JanelaFalsa:
    """Em vez de mexer nas janelas de verdade, só registra a pasta pedida."""

    def __init__(self, aberto):
        self.aberto = aberto
        self.erro = None

    def ir_para(self, pasta):
        if self.erro:
            raise self.erro
        self.aberto.append(pasta)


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
            'XDG_DOWNLOAD_DIR="$HOME/Downloads"\nXDG_PICTURES_DIR="$HOME/Imagens"\n'
        )
        (self.home / "Imagens").mkdir()

        self.aberto = []
        self.janela = _JanelaFalsa(self.aberto)
        for alvo, novo in (
            ("leonidas.skills.arquivos._home", lambda: self.home),
            ("leonidas.skills.arquivos._janela", self.janela),
            (
                "leonidas.skills.arquivos.abrir_caminho",
                lambda caminho, home: self.aberto.append(caminho),
            ),
        ):
            patcher = mock.patch(alvo, novo)
            patcher.start()
            self.addCleanup(patcher.stop)
        for objeto, nome, novo in (
            (despacho, "_gerente", Gerente()),
            (skill_arquivos, "_navegacao", Navegacao()),
        ):
            patcher = mock.patch.object(objeto, nome, novo)
            patcher.start()
            self.addCleanup(patcher.stop)

    def falar(self, frase):
        return despacho.processar(frase, por_voz=True)


class TestNavegarPorVoz(Base):
    def test_desce_pelas_subpastas(self):
        self.falar("abra a pasta downloads")
        self.falar("abra a pasta imagens")
        self.falar("abra a pasta print")
        self.assertEqual(self.aberto, [self.downloads, self.imagens, self.print])

    def test_sem_navegacao_a_pasta_padrao_vence(self):
        self.falar("abra a pasta imagens")
        self.assertEqual(self.aberto, [self.home / "Imagens"])

    def test_caminho_com_barra(self):
        resposta = self.falar("abra a pasta downloads barra imagens barra print")
        self.assertEqual(resposta, "Abrindo Print.")
        self.assertEqual(self.aberto, [self.print])

    def test_caminho_vira_a_pasta_atual(self):
        self.falar("abra a pasta downloads barra imagens")
        self.falar("abra a pasta print")
        self.assertEqual(self.aberto, [self.imagens, self.print])

    def test_pasta_com_o_mesmo_nome_dentro_dela_mesma(self):
        (self.home / "leonidas" / "leonidas").mkdir(parents=True)
        self.falar("abra a pasta leonidas")
        self.falar("abra a pasta leonidas")
        self.assertEqual(
            self.aberto, [self.home / "leonidas", self.home / "leonidas" / "leonidas"]
        )

    def test_nome_que_nao_esta_na_pasta_atual_busca_no_resto(self):
        self.falar("abra a pasta print")
        self.falar("abra a pasta downloads")
        self.assertEqual(self.aberto, [self.print, self.downloads])

    def test_falha_ao_abrir_nao_muda_a_pasta_atual(self):
        self.falar("abra a pasta downloads")
        self.falar("abra a pasta fantasma")
        self.falar("abra a pasta imagens")
        self.assertEqual(self.aberto, [self.downloads, self.imagens])

    def test_falha_ao_navegar_nao_muda_a_pasta_atual(self):
        self.falar("abra a pasta downloads")
        self.janela.erro = ErroAcao("Não consegui navegar na janela do Arquivos.")
        self.falar("abra a pasta imagens")
        self.janela.erro = None
        self.falar("abra a pasta imagens")
        self.assertEqual(self.aberto, [self.downloads, self.imagens])

    def test_arquivo_na_pasta_atual(self):
        (self.imagens / "foto.png").write_text("x")
        (self.home / "Outra").mkdir()
        (self.home / "Outra" / "foto.png").write_text("y")
        self.falar("abra a pasta downloads barra imagens")
        self.assertEqual(self.falar("abra o arquivo foto"), "Abrindo foto.png.")
        self.assertEqual(self.aberto[-1], self.imagens / "foto.png")

    def test_arquivo_com_caminho(self):
        (self.imagens / "foto.png").write_text("x")
        self.falar("abra o arquivo downloads barra imagens barra foto")
        self.assertEqual(self.aberto, [self.imagens / "foto.png"])

    def test_abrir_arquivo_nao_muda_a_pasta_atual(self):
        (self.downloads / "nota.txt").write_text("x")
        self.falar("abra a pasta downloads")
        self.falar("abra o arquivo nota")
        self.falar("abra a pasta imagens")
        self.assertEqual(self.aberto[-1], self.imagens)

    def test_copiar_acha_o_arquivo_fora_da_pasta_atual(self):
        (self.home / "Origem").mkdir()
        (self.home / "Origem" / "nota.txt").write_text("oi")
        (self.home / "Destino").mkdir()
        self.falar("abra a pasta destino")
        pergunta = self.falar("copie o arquivo nota para destino")
        self.assertIn("Copiar nota.txt, da pasta Origem, para Destino?", pergunta)


class TestVoltarEAcima(Base):
    def test_voltar_e_avancar(self):
        self.falar("abra a pasta downloads")
        self.falar("abra a pasta imagens")
        self.falar("abra a pasta print")
        self.assertEqual(self.falar("voltar"), "Voltando para Imagens.")
        self.assertEqual(self.falar("voltar"), "Voltando para Downloads.")
        self.assertEqual(self.falar("voltar"), "Não tenho uma pasta anterior.")
        self.assertEqual(self.falar("avançar"), "Avançando para Imagens.")
        self.assertEqual(
            self.aberto,
            [self.downloads, self.imagens, self.print, self.imagens, self.downloads, self.imagens],
        )

    def test_depois_de_voltar_a_busca_parte_da_pasta_em_que_se_esta(self):
        self.falar("abra a pasta downloads")
        self.falar("abra a pasta imagens")
        self.falar("voltar")  # de volta em Downloads
        self.falar("abra a pasta print")
        self.assertEqual(self.aberto[-1], self.print)

    def test_sem_pasta_aberta_nao_ha_para_onde_voltar(self):
        self.assertEqual(self.falar("voltar"), "Não tenho uma pasta anterior.")
        self.assertEqual(self.falar("avançar"), "Não tenho uma pasta seguinte.")
        self.assertEqual(self.aberto, [])

    def test_pasta_acima(self):
        self.falar("abra a pasta downloads barra imagens barra print")
        self.assertEqual(self.falar("pasta acima"), "Subindo para Imagens.")
        self.assertEqual(self.falar("suba uma pasta"), "Subindo para Downloads.")
        self.assertEqual(self.aberto, [self.print, self.imagens, self.downloads])

    def test_pasta_acima_para_na_pasta_pessoal(self):
        self.falar("abra a pasta downloads")
        self.assertEqual(self.falar("pasta acima"), "Subindo para home.")
        self.assertEqual(self.falar("pasta acima"), "Já estou na pasta pessoal.")
        self.assertEqual(self.aberto, [self.downloads, self.home])

    def test_pasta_acima_sem_pasta_aberta(self):
        self.assertEqual(self.falar("pasta acima"), "Abra uma pasta primeiro.")

    def test_pasta_acima_entra_no_historico(self):
        self.falar("abra a pasta downloads barra imagens")
        self.falar("pasta acima")
        self.assertEqual(self.falar("voltar"), "Voltando para Imagens.")

    def test_falha_ao_voltar_nao_muda_o_historico(self):
        self.falar("abra a pasta downloads")
        self.falar("abra a pasta imagens")
        self.janela.erro = ErroAcao("Não consegui navegar na janela do Arquivos.")
        self.assertEqual(
            self.falar("voltar"), "Não consegui navegar na janela do Arquivos."
        )
        self.janela.erro = None
        self.assertEqual(self.falar("voltar"), "Voltando para Downloads.")
        

if __name__ == "__main__":
    unittest.main()