import unittest
from unittest import mock

from leonidas.interface import comandos
from leonidas.router import interpretar
from leonidas.skills import consultas_projetos as consultas


class TestFrases(unittest.TestCase):
    def test_frases_chegam_a_skill_certa(self):
        casos = {
            "status do git": ("git_status", {}),
            "status do git do Leo": ("git_status", {"projeto": "leo"}),
            "leia o arquivo ideias": ("ler_arquivo", {"nome": "ideias"}),
            "leia o arquivo ideias na pasta projetos":
                ("ler_arquivo", {"nome": "ideias", "pasta": "projetos"}),
            "como está o projeto Reabilita360?": ("projeto_estado", {"projeto": "reabilita360"}),
            "o que eu anotei sobre alemão": ("buscar_notas", {"consulta": "alemao"}),
            "o que você consegue fazer?": ("capacidades", {}),
        }
        for frase, (skill, argumentos) in casos.items():
            with self.subTest(frase=frase):
                intencao = interpretar(frase)
                self.assertEqual(intencao and intencao.skill, skill)
                for nome, valor in argumentos.items():
                    self.assertEqual(intencao.argumentos[nome].lower(), valor)

    def test_no_site_arquivos_e_notas_nao_sao_lidos(self):
        for frase in ("leia o arquivo ideias", "o que eu anotei sobre alemão"):
            self.assertIsNone(comandos.preparar(frase), frase)
        self.assertIsNotNone(comandos.preparar("o que você consegue fazer"))

    def test_git_do_leo_e_o_leonidas(self):
        with mock.patch.object(consultas.git_status, "texto", return_value="ok") as texto:
            consultas.estado_do_git("leo")
        texto.assert_called_once_with("leonidas")

    def test_resposta_longa_e_cortada(self):
        with mock.patch.object(consultas.leitura, "texto", return_value="# x " * 1000):
            resposta = consultas.ler_arquivo("a")
        self.assertLess(len(resposta), consultas.FALA_MAXIMA + 20)
        self.assertTrue(resposta.endswith("e tem mais."))


if __name__ == "__main__":
    unittest.main()
