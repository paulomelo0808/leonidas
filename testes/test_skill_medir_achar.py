import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.arquivos import inspecao, navegacao
from leonidas.arquivos.acoes import ErroAcao
from leonidas.router import interpretar
from leonidas.skills import arquivos as base


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.docs = self.home / "Documentos"
        self.fotos = self.home / "Fotos"
        self.projeto = self.docs / "Projeto"
        (self.projeto / "sub").mkdir(parents=True)
        self.fotos.mkdir()
        (self.projeto / "a.txt").write_text("alfa")
        (self.projeto / "sub" / "b.txt").write_text("beta")
        (self.projeto / "grande.bin").write_bytes(b"x" * 2500)  # total: 2508 bytes
        self.janela = mock.Mock()
        for troca in (
            mock.patch.object(base, "_home", return_value=self.home),
            mock.patch.object(base, "_navegacao", navegacao.Navegacao()),
            mock.patch.object(base, "_janela", self.janela),
        ):
            troca.start()
            self.addCleanup(troca.stop)

    def dizer(self, texto):
        return despacho.processar(texto)


class TestMedir(Base):
    def test_tamanho_da_pasta(self):
        self.assertEqual(self.dizer("Quanto ocupa a pasta Projeto"), "Projeto ocupa 2,5 kilobytes.")

    def test_tamanho_do_arquivo(self):
        resposta = self.dizer("Qual o tamanho do arquivo grande")
        self.assertEqual(resposta, "grande.bin ocupa 2,5 kilobytes.")

    def test_tamanho_da_pasta_atual(self):
        base._navegacao.lembrar(self.projeto)
        for frase in ("Quanto ocupa esta pasta", "Qual o tamanho desta pasta", "Quanto pesa aqui"):
            with self.subTest(frase=frase):
                self.assertEqual(self.dizer(frase), "Projeto ocupa 2,5 kilobytes.")

    def test_sem_pasta_atual(self):
        self.assertEqual(self.dizer("Quanto ocupa esta pasta"), "Abra uma pasta primeiro.")
        self.assertEqual(self.dizer("Quantos arquivos tem aqui"), "Abra uma pasta primeiro.")

    def test_pasta_grande_demais(self):
        grande = inspecao.Resumo(5_000_000_000, 0, 0, True)
        with mock.patch.object(inspecao, "inspecionar", return_value=grande):
            resposta = self.dizer("Quanto ocupa a pasta Projeto")
        self.assertEqual(
            resposta,
            "Projeto ocupa pelo menos 5 gigabytes; é grande demais para medir por inteiro.",
        )

    def test_nao_encontrou(self):
        self.assertIn("Não encontrei", self.dizer("Quanto ocupa a pasta Fantasma"))

    def test_quantos_na_pasta_atual(self):
        base._navegacao.lembrar(self.projeto)
        for frase in ("Quantos arquivos tem aqui", "Quantos arquivos tem nesta pasta"):
            with self.subTest(frase=frase):
                self.assertEqual(self.dizer(frase), "Em Projeto há 2 arquivos e 1 pasta.")

    def test_quantos_numa_pasta_pelo_nome(self):
        self.assertEqual(
            self.dizer("Quantos arquivos tem na pasta Projeto"),
            "Em Projeto há 2 arquivos e 1 pasta.",
        )

    def test_singular_e_pasta_vazia(self):
        (self.docs / "Uma").mkdir()
        (self.docs / "Uma" / "x.txt").write_text("x")
        (self.docs / "Vazia").mkdir()
        self.assertEqual(self.dizer("Quantos arquivos tem na pasta Uma"), "Em Uma há 1 arquivo.")
        self.assertEqual(self.dizer("Quantos arquivos tem na pasta Vazia"), "A pasta Vazia está vazia.")


class TestOndeEsta(Base):
    def test_arquivo_unico_diz_o_lugar_e_abre_a_pasta(self):
        resposta = self.dizer("Onde está o arquivo grande")
        self.assertEqual(resposta, "grande.bin está em Projeto, dentro de Documentos.")
        self.janela.ir_para.assert_called_once_with(self.projeto)
        self.assertEqual(base._navegacao.atual(), self.projeto)

    def test_pasta(self):
        self.assertEqual(self.dizer("Onde fica a pasta Projeto"), "Projeto está em Documentos.")

    def test_na_pasta_pessoal(self):
        (self.home / "solto.txt").write_text("x")
        self.assertEqual(self.dizer("Onde está o arquivo solto"), "solto.txt está na sua pasta pessoal.")

    def test_nome_repetido_lista_os_lugares_e_nao_abre_nada(self):
        (self.docs / "nota.txt").write_text("1")
        (self.fotos / "nota.txt").write_text("2")
        resposta = self.dizer("Onde está o arquivo nota")
        self.assertEqual(resposta, "Achei 2 arquivos chamados nota, em Documentos, Fotos.")
        self.janela.ir_para.assert_not_called()

    def test_nao_encontrou(self):
        self.assertIn("Não encontrei o arquivo", self.dizer("Onde está o arquivo fantasma"))
        self.janela.ir_para.assert_not_called()

    def test_falha_ao_abrir_a_pasta(self):
        self.janela.ir_para.side_effect = ErroAcao("x")
        resposta = self.dizer("Onde está o arquivo grande")
        self.assertIn("grande.bin está em Projeto", resposta)
        self.assertIn("Não consegui abrir a pasta", resposta)


class TestRegras(unittest.TestCase):
    def test_regras(self):
        casos = {
            "Quanto ocupa a pasta Projeto": ("tamanho", {"tipo": "pasta", "nome": "projeto"}),
            "Qual é o tamanho do arquivo relatório": ("tamanho", {"tipo": "arquivo", "nome": "relatorio"}),
            "Quanto ocupa esta pasta": ("tamanho_atual", {}),
            "Qual o tamanho da pasta atual": ("tamanho_atual", {}),
            "Quantos arquivos tem aqui": ("contar_atual", {}),
            "Quantos itens tem na pasta atual": ("contar_atual", {}),
            "Quantos arquivos tem na pasta Downloads": ("contar", {"nome": "downloads"}),
            "Onde está o arquivo relatório": ("onde_esta", {"tipo": "arquivo", "nome": "relatorio"}),
            "Onde fica a pasta Leonidas": ("onde_esta", {"tipo": "pasta", "nome": "leonidas"}),
        }
        for texto, (skill, argumentos) in casos.items():
            with self.subTest(texto=texto):
                achou = interpretar(texto)
                self.assertEqual((achou.skill, achou.argumentos), (skill, argumentos))
