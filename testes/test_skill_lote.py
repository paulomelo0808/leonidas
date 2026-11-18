import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho
from leonidas.arquivos import lote, navegacao
from leonidas.confirmacao import Gerente
from leonidas.router import interpretar
from leonidas.skills import arquivos as base


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name).resolve() / "home"
        self.baixados = self.home / "Downloads"
        self.docs = self.home / "Documentos"
        (self.baixados / "Sub").mkdir(parents=True)
        self.docs.mkdir()
        for nome in ("a.pdf", "b.pdf", "c.png", "notas.txt"):
            (self.baixados / nome).write_text("x")
        (self.baixados / "Sub" / "z.pdf").write_text("x")
        for troca in (
            mock.patch.object(base, "_home", return_value=self.home),
            mock.patch.object(base, "_navegacao", navegacao.Navegacao()),
            mock.patch.object(despacho, "_gerente", Gerente()),
        ):
            troca.start()
            self.addCleanup(troca.stop)

    def dizer(self, texto):
        return despacho.processar(texto)


class TestLote(Base):
    def test_pergunta_cita_quantidade_categoria_e_pastas(self):
        self.assertEqual(
            self.dizer("Mova todos os PDFs de Downloads para Documentos"),
            "Mover 2 PDFs de Downloads para Documentos? Diga sim ou não.",
        )

    def test_sim_move_e_relata(self):
        self.dizer("Mova todos os PDFs de Downloads para Documentos")
        self.assertEqual(self.dizer("sim"), "Movi 2 PDFs para Documentos.")
        self.assertTrue((self.docs / "a.pdf").exists() and (self.docs / "b.pdf").exists())
        self.assertFalse((self.baixados / "a.pdf").exists())
        self.assertTrue((self.baixados / "Sub" / "z.pdf").exists())  # subpastas não entram
        self.assertTrue((self.baixados / "c.png").exists())

    def test_nao_nao_mexe_em_nada(self):
        self.dizer("Mova todos os PDFs de Downloads para Documentos")
        self.dizer("não")
        self.assertTrue((self.baixados / "a.pdf").exists())
        self.assertFalse((self.docs / "a.pdf").exists())

    def test_copiar_mantem_os_originais(self):
        pergunta = self.dizer("Copie todas as imagens de Downloads para Documentos")
        self.assertEqual(pergunta, "Copiar 1 imagem de Downloads para Documentos? Diga sim ou não.")
        self.assertEqual(self.dizer("sim"), "Copiei 1 imagem para Documentos.")
        self.assertTrue((self.baixados / "c.png").exists())
        self.assertTrue((self.docs / "c.png").exists())

    def test_nome_repetido_no_destino_e_pulado(self):
        (self.docs / "a.pdf").write_text("antigo")
        self.dizer("Mova todos os PDFs de Downloads para Documentos")
        self.assertEqual(
            self.dizer("sim"), "Movi 1 de 2 PDFs para Documentos. 1 já existia lá."
        )
        self.assertEqual((self.docs / "a.pdf").read_text(), "antigo")

    def test_nenhum_arquivo_da_categoria(self):
        self.assertEqual(
            self.dizer("Mova todos os vídeos de Downloads para Documentos"),
            "Não achei vídeos em Downloads.",
        )

    def test_categoria_desconhecida(self):
        resposta = self.dizer("Mova todos os arquivos de Downloads para Documentos")
        self.assertIn("Não sei o que são arquivos", resposta)

    def test_origem_na_pasta_atual(self):
        base._navegacao.lembrar(self.baixados)
        for frase in (
            "Mova todos os PDFs daqui para Documentos",
            "Mova todos os PDFs da pasta atual para Documentos",
        ):
            with self.subTest(frase=frase):
                self.assertEqual(
                    self.dizer(frase),
                    "Mover 2 PDFs de Downloads para Documentos? Diga sim ou não.",
                )
                self.dizer("não")

    def test_destino_aqui(self):
        base._navegacao.lembrar(self.docs)
        pergunta = self.dizer("Copie todos os PDFs de Downloads para aqui")
        self.assertEqual(pergunta, "Copiar 2 PDFs de Downloads para Documentos? Diga sim ou não.")

    def test_pasta_acima_e_a_de_cima_da_pasta_de_origem(self):
        pergunta = self.dizer("Mova todos os PDFs de Sub para a pasta acima")
        self.assertEqual(pergunta, "Mover 1 PDF de Sub para Downloads? Diga sim ou não.")

    def test_mesma_pasta(self):
        resposta = self.dizer("Mova todos os PDFs de Downloads para Downloads")
        self.assertIn("mesma pasta", resposta)

    def test_limite(self):
        with mock.patch.object(lote, "MAXIMO", 1):
            resposta = self.dizer("Mova todos os PDFs de Downloads para Documentos")
        self.assertEqual(resposta, "São 2 PDFs em Downloads; é coisa demais para fazer por voz.")


class TestRegras(unittest.TestCase):
    def test_regras(self):
        casos = {
            "Mova todos os PDFs de Downloads para Documentos": (
                "mover_lote",
                {"categoria": "pdfs", "origem": "de downloads", "destino": "documentos"},
            ),
            "Copie todas as fotos da pasta atual para aqui": (
                "copiar_lote",
                {"categoria": "fotos", "origem": "da pasta atual", "destino": "aqui"},
            ),
            "Move todas as imagens daqui pra Fotos.": (
                "mover_lote",
                {"categoria": "imagens", "origem": "daqui", "destino": "fotos"},
            ),
        }
        for texto, (skill, argumentos) in casos.items():
            with self.subTest(texto=texto):
                achou = interpretar(texto)
                self.assertEqual((achou.skill, achou.argumentos), (skill, argumentos))

    def test_regras_antigas_continuam(self):
        self.assertEqual(interpretar("Mova o arquivo nota para destino").skill, "mover")
        self.assertEqual(interpretar("Copie a pasta fotos para backup").skill, "copiar")
