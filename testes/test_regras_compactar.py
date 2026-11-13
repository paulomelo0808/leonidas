import unittest

from leonidas.router import interpretar


class TestRegrasCompactar(unittest.TestCase):
    def test_compactar(self):
        casos = {
            "Compacte a pasta Projeto": {"tipo": "pasta", "nome": "projeto"},
            "Compacta o arquivo relatório": {"tipo": "arquivo", "nome": "relatorio"},
            "Compactar a pasta Fotos de Viagem.": {"tipo": "pasta", "nome": "fotos de viagem"},
        }
        for texto, argumentos in casos.items():
            with self.subTest(texto=texto):
                achou = interpretar(texto)
                self.assertEqual((achou.skill, achou.argumentos), ("compactar", argumentos))

    def test_extrair(self):
        for texto in ("Extraia o arquivo pacote", "Descompacte o arquivo pacote.", "Extrair arquivo pacote"):
            with self.subTest(texto=texto):
                achou = interpretar(texto)
                self.assertEqual((achou.skill, achou.argumentos), ("extrair", {"nome": "pacote"}))
