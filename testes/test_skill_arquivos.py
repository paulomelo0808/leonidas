import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.arquivos.acoes import ErroAcao
from leonidas.confirmacao import Gerente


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
        self.origem = self.home / "Origem"
        self.destino = self.home / "Destino"
        self.origem.mkdir(parents=True)
        self.destino.mkdir()
        self.nota = self.origem / "nota.txt"
        self.nota.write_text("oi")

        patcher = mock.patch("leonidas.skills.arquivos._home", lambda: self.home)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(despacho, "_gerente", Gerente())
        patcher.start()
        self.addCleanup(patcher.stop)
        self.aberto = []
        patcher = mock.patch(
            "leonidas.skills.arquivos.abrir_caminho",
            lambda caminho, home: self.aberto.append(caminho),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.janela = _JanelaFalsa(self.aberto)
        patcher = mock.patch(
            "leonidas.skills.arquivos._janela",
            self.janela,
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def falar(self, frase, por_voz=True):
        return despacho.processar(frase, por_voz=por_voz)



class TestAbrir(Base):
    def test_abrir_pasta(self):
        self.assertEqual(self.falar("abra a pasta destino"), "Abrindo Destino.")
        self.assertEqual(self.aberto, [self.destino])

    def test_abrir_pasta_com_de(self):
        self.falar("abra a pasta de destino")
        self.assertEqual(self.aberto, [self.destino])

    def test_abrir_arquivo(self):
        self.assertEqual(self.falar("abra o arquivo nota"), "Abrindo nota.txt.")
        self.assertEqual(self.aberto, [self.nota])

    def test_falha_ao_navegar_devolve_a_mensagem(self):
        self.janela.erro = ErroAcao("Não consegui navegar na janela do Arquivos.")
        self.assertEqual(
            self.falar("abra a pasta destino"),
            "Não consegui navegar na janela do Arquivos.",
        )

    def test_abrir_pasta_pessoal(self):
        self.assertEqual(self.falar("abra a pasta pessoal"), "Abrindo home.")
        self.assertEqual(self.aberto, [self.home])

    def test_abrir_nao_encontrado(self):
        self.assertEqual(
            self.falar("abra a pasta fantasma"),
            "Não encontrei a pasta fantasma.",
        )
        self.assertEqual(self.aberto, [])

    def test_abrir_pasta_repetida_escolhe_a_mais_perto_da_home(self):
        fundo = self.home / "projeto" / "projeto"
        fundo.mkdir(parents=True)
        self.assertEqual(self.falar("abra a pasta projeto"), "Abrindo projeto.")
        self.assertEqual(self.aberto, [self.home / "projeto"])

    def test_abrir_empate_no_mesmo_nivel_continua_ambiguo(self):
        (self.origem / "docs").mkdir()
        (self.destino / "docs").mkdir()
        resposta = self.falar("abra a pasta docs")
        self.assertIn("Achei 2 pastas chamados docs", resposta)
        self.assertEqual(self.aberto, [])

    def test_mover_nome_repetido_nao_desempata(self):
        (self.home / "projeto" / "projeto").mkdir(parents=True)
        resposta = self.falar("mova a pasta projeto para destino")
        self.assertIn("Achei 2 pastas chamados projeto", resposta)

    def test_abrir_ambiguo(self):
        (self.destino / "nota.txt").write_text("x")
        resposta = self.falar("abra o arquivo nota")
        self.assertIn("Achei 2 arquivos chamados nota", resposta)
        self.assertEqual(self.aberto, [])


class TestCopiar(Base):
    def test_pergunta_e_depois_copia(self):
        pergunta = self.falar("copie o arquivo nota para destino")
        self.assertEqual(pergunta, "Copiar nota.txt, da pasta Origem, para Destino? Diga sim ou não.")
        self.assertFalse((self.destino / "nota.txt").exists())
        self.assertEqual(self.falar("sim"), "Copiei nota.txt para Destino.")
        self.assertEqual((self.destino / "nota.txt").read_text(), "oi")
        self.assertTrue(self.nota.exists())

    def test_por_texto_tambem_pergunta(self):
        pergunta = self.falar("copie o arquivo nota para destino", por_voz=False)
        self.assertIn("Diga sim ou não", pergunta)
        self.assertFalse((self.destino / "nota.txt").exists())

    def test_destino_com_a_pasta(self):
        pergunta = self.falar("copie o arquivo nota para a pasta de destino")
        self.assertIn("para Destino?", pergunta)

    def test_nao_cancela(self):
        self.falar("copie o arquivo nota para destino")
        self.assertEqual(self.falar("não"), "Cancelado.")
        self.assertFalse((self.destino / "nota.txt").exists())

    def test_conflito_que_surge_antes_do_sim_nao_sobrescreve(self):
        self.falar("copie o arquivo nota para destino")
        (self.destino / "nota.txt").write_text("outro")  # surge depois da pergunta
        self.assertEqual(self.falar("sim"), "Já existe nota.txt em Destino.")
        self.assertEqual((self.destino / "nota.txt").read_text(), "outro")

    def test_nome_repetido_na_home_e_ambiguo(self):
        (self.destino / "nota.txt").write_text("outro")
        resposta = self.falar("copie o arquivo nota para destino")
        self.assertIn("Achei 2 arquivos chamados nota", resposta)

    def test_origem_nao_encontrada_nao_pergunta(self):
        self.assertEqual(
            self.falar("copie o arquivo fantasma para destino"),
            "Não encontrei o arquivo fantasma.",
        )

    def test_destino_nao_encontrado_nao_pergunta(self):
        self.assertEqual(
            self.falar("copie o arquivo nota para lugar nenhum"),
            "Não encontrei a pasta lugar nenhum.",
        )


class TestMover(Base):
    def test_pergunta_e_move(self):
        pergunta = self.falar("mova o arquivo nota para destino")
        self.assertEqual(pergunta, "Mover nota.txt, da pasta Origem, para Destino? Diga sim ou não.")
        self.assertTrue(self.nota.exists())
        self.assertEqual(self.falar("sim"), "Movi nota.txt para Destino.")
        self.assertFalse(self.nota.exists())
        self.assertTrue((self.destino / "nota.txt").exists())

    def test_move_pasta(self):
        self.falar("mova a pasta origem para destino")
        self.assertEqual(self.falar("sim"), "Movi Origem para Destino.")
        self.assertTrue((self.destino / "Origem" / "nota.txt").exists())


class TestExcluir(Base):
    def test_pergunta_e_manda_para_a_lixeira(self):
        with mock.patch("leonidas.arquivos.acoes.lixeira") as lixeira:
            pergunta = self.falar("exclua o arquivo nota")
            self.assertEqual(
                pergunta, "Mandar nota.txt, da pasta Origem, para a lixeira? Diga sim ou não."
            )
            lixeira.assert_not_called()
            self.assertEqual(self.falar("sim"), "Mandei nota.txt para a lixeira.")
            lixeira.assert_called_once_with(self.nota, self.home)

    def test_nao_cancela_e_nao_chama_a_lixeira(self):
        with mock.patch("leonidas.arquivos.acoes.lixeira") as lixeira:
            self.falar("apague o arquivo nota")
            self.assertEqual(self.falar("não"), "Cancelado.")
            lixeira.assert_not_called()

    def test_pasta_principal_e_recusada_depois_do_sim(self):
        (self.home / "Documentos").mkdir()
        (self.home / ".config").mkdir()
        (self.home / ".config" / "user-dirs.dirs").write_text(
            'XDG_DOCUMENTS_DIR="$HOME/Documentos"\n'
        )
        self.falar("exclua a pasta documentos")
        resposta = self.falar("sim")
        self.assertEqual(
            resposta, "Documentos é uma pasta principal; não mexo nela."
        )
        self.assertTrue((self.home / "Documentos").exists())


if __name__ == "__main__":
    unittest.main()