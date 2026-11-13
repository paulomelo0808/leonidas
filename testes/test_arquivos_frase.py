import unittest

from leonidas.arquivos import frase


class TestCriar(unittest.TestCase):
    def test_pasta_simples(self):
        self.assertEqual(frase.interpretar_criar("Crie a pasta Testes", "pasta"), ("Testes", None))

    def test_dentro_de_e_em(self):
        casos = {
            "Crie a pasta Relatório Final dentro de Documentos.": ("Relatório Final", "Documentos"),
            "Crie a pasta Notas em Documentos": ("Notas", "Documentos"),
            "Crie a pasta Projetos em andamento dentro de Documentos": ("Projetos em andamento", "Documentos"),
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(frase.interpretar_criar(texto, "pasta"), esperado)

    def test_aqui_artigos_e_chamada(self):
        self.assertEqual(frase.interpretar_criar("Crie a pasta Notas aqui", "pasta"), ("Notas", None))
        self.assertEqual(frase.interpretar_criar("Crie uma nova pasta chamada Testes", "pasta"), ("Testes", None))

    def test_ponto_falado_so_vale_em_arquivo(self):
        self.assertEqual(frase.interpretar_criar("Crie o arquivo ideias ponto txt", "arquivo"), ("ideias.txt", None))
        self.assertEqual(frase.interpretar_criar("Crie a pasta v ponto dois", "pasta"), ("v ponto dois", None))

    def test_sem_nome(self):
        self.assertIsNone(frase.interpretar_criar("Crie algo", "pasta"))


class TestRenomear(unittest.TestCase):
    def test_novo_nome(self):
        self.assertEqual(frase.interpretar_renomear("Renomeie o arquivo relatório para Final", "arquivo"), "Final")
        self.assertEqual(frase.interpretar_renomear("Renomeie a pasta antiga para Nova Pasta.", "pasta"), "Nova Pasta")

    def test_vale_o_ultimo_para(self):
        self.assertEqual(frase.interpretar_renomear("Renomeie o arquivo ir para casa para Final", "arquivo"), "Final")

    def test_ponto_falado(self):
        self.assertEqual(frase.interpretar_renomear("Renomeie o arquivo a para b ponto txt", "arquivo"), "b.txt")

    def test_sem_para(self):
        self.assertIsNone(frase.interpretar_renomear("Renomeie o arquivo relatório", "arquivo"))