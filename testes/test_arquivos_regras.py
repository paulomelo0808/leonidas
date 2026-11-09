import unittest

from leonidas.router import interpretar


class TestRegrasArquivos(unittest.TestCase):
    def _intencao(self, frase):
        achou = interpretar(frase)
        self.assertIsNotNone(achou, frase)
        return achou

    def test_abrir_pasta(self):
        achou = self._intencao("Abra a pasta Downloads.")
        self.assertEqual(achou.skill, "abrir_pasta")
        self.assertEqual(achou.argumentos, {"nome": "downloads"})

    def test_abrir_arquivo_com_acento(self):
        achou = self._intencao("Abre o arquivo relatório final")
        self.assertEqual(achou.skill, "abrir_arquivo")
        self.assertEqual(achou.argumentos, {"nome": "relatorio final"})

    def test_copiar(self):
        achou = self._intencao("Copie o arquivo nota para a pasta Documentos")
        self.assertEqual(achou.skill, "copiar")
        self.assertEqual(
            achou.argumentos,
            {"tipo": "arquivo", "nome": "nota", "destino": "a pasta documentos"},
        )

    def test_mover_pasta(self):
        achou = self._intencao("Mova a pasta projeto pra documentos")
        self.assertEqual(achou.skill, "mover")
        self.assertEqual(
            achou.argumentos,
            {"tipo": "pasta", "nome": "projeto", "destino": "documentos"},
        )

    def test_excluir_varios_verbos(self):
        for verbo in ("exclua", "apague", "delete", "remova"):
            achou = self._intencao(f"{verbo} o arquivo nota")
            self.assertEqual(achou.skill, "excluir", verbo)
            self.assertEqual(achou.argumentos, {"tipo": "arquivo", "nome": "nota"})

    def test_abrir_programa_continua_sendo_app(self):
        self.assertEqual(self._intencao("abra o chrome").skill, "abrir_app")
        self.assertEqual(self._intencao("abra o zed").skill, "abrir_app")

    def test_sem_a_palavra_arquivo_ou_pasta_nao_e_de_arquivos(self):
        self.assertIsNone(interpretar("exclua a nota"))
        self.assertNotEqual(self._intencao("abra a nota").skill, "abrir_arquivo")

    def test_mover_sem_destino_nao_casa(self):
        self.assertIsNone(interpretar("mova o arquivo nota"))

    def test_voltar(self):
        for frase in (
            "Voltar.", "Volte", "volta", "Volte para a pasta anterior.",
            "Abra a pasta anterior", "pasta anterior",
        ):
            self.assertEqual(self._intencao(frase).skill, "voltar", frase)

    def test_avancar(self):
        for frase in (
            "Avançar.", "Avance", "avance para a próxima pasta",
            "avance para a pasta seguinte", "pasta seguinte", "próxima pasta",
        ):
            self.assertEqual(self._intencao(frase).skill, "avancar", frase)

    def test_pasta_acima(self):
        for frase in (
            "Pasta acima.", "Abra a pasta acima", "Vá para a pasta de cima",
            "Suba", "Suba uma pasta", "Sobe um nível", "ir para a pasta pai",
        ):
            self.assertEqual(self._intencao(frase).skill, "pasta_acima", frase)

    def test_abrir_pasta_continua_sendo_abrir_pasta(self):
        achou = self._intencao("abra a pasta downloads")
        self.assertEqual(achou.skill, "abrir_pasta")

    def test_janela_continua_funcionando(self):
        self.assertEqual(self._intencao("maximize o chrome").skill, "janela")


if __name__ == "__main__":
    unittest.main()