import unittest

from leonidas.router import interpretar


class TestRegras(unittest.TestCase):
    def intencao(self, frase):
        achou = interpretar(frase)
        self.assertIsNotNone(achou, frase)
        return achou

    def test_criar_guarda_a_frase_original(self):
        frase = "Crie a pasta Relatório dentro de Documentos."
        achou = self.intencao(frase)
        self.assertEqual(achou.skill, "criar")
        self.assertEqual(achou.argumentos, {"tipo": "pasta", "original": frase})

    def test_criar_arquivo(self):
        achou = self.intencao("Cria um novo arquivo ideias ponto txt")
        self.assertEqual((achou.skill, achou.argumentos["tipo"]), ("criar", "arquivo"))

    def test_renomear(self):
        frase = "Renomeie o arquivo relatório para Final"
        achou = self.intencao(frase)
        self.assertEqual(achou.skill, "renomear")
        self.assertEqual(
            achou.argumentos,
            {"tipo": "arquivo", "nome": "relatorio", "original": frase},
        )

    def test_lixeira(self):
        casos = {
            "Abra a lixeira": "abrir_lixeira",
            "Abre lixeira": "abrir_lixeira",
            "Esvazie a lixeira": "esvaziar_lixeira",
            "Esvaziar a lixeira.": "esvaziar_lixeira",
            "Recupere o último arquivo excluído": "recuperar_ultimo",
            "Recupera o último": "recuperar_ultimo",
            "Recuperar o último item apagado da lixeira": "recuperar_ultimo",
            "Desfaça a última exclusão": "recuperar_ultimo",
        }
        for texto, skill in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(self.intencao(texto).skill, skill)

    def test_nao_atrapalha_as_regras_antigas(self):
        self.assertEqual(self.intencao("Abra a pasta lixeira").skill, "abrir_pasta")
        self.assertNotEqual(self.intencao("Restaure o Zed").skill, "recuperar_ultimo")
