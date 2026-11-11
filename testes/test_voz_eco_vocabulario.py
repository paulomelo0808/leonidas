import unittest

from leonidas.voz.transcrever import repete_a_dica

DICA = (
    "Abra, feche, maximize, minimize, restaure, copie, mova, exclua, apague, "
    "pasta, arquivo, Downloads, Documentos: Vim, Zed, Logs, Ajuda, Vídeos, Chrome."
)


class TestEcoComVocabulario(unittest.TestCase):
    def test_eco_com_blocos_repetidos(self):
        texto = "Abra feche maximize restaure copie Vim Zed Logs Ajuda Vim Zed Logs Vídeos"
        self.assertTrue(repete_a_dica(texto, DICA))

    def test_eco_embaralhado(self):
        self.assertTrue(repete_a_dica("Zed Vim Chrome Logs Abra feche", DICA))

    def test_cinco_palavras_da_dica_contam_como_eco(self):
        self.assertTrue(repete_a_dica("Chrome Zed Vim Logs Ajuda", DICA))

    def test_quatro_nomes_de_apps_fora_de_ordem_sao_eco(self):
        self.assertTrue(repete_a_dica("Chrome Zed Vim Logs", DICA))

    def test_ecos_plausiveis_da_dica_nova(self):
        for texto in (
            "Abra, feche, maximize, minimize, restaure, copie, mova.",
            "Abra feche maximize restaure restaure restaure",
            "Mova, exclua, apague, pasta, arquivo",
            "Downloads Documentos Vim Zed Logs Ajuda",
        ):
            self.assertTrue(repete_a_dica(texto, DICA), texto)

    def test_comandos_de_arquivos_nao_sao_eco(self):
        # "Abra pasta Downloads" tem 3 palavras na ordem da dica: não pode ser eco.
        for frase in (
            "Abra pasta Downloads.",
            "Abra a pasta de Downloads.",
            "Exclua arquivo Zed.",
            "Copie pasta Vim para Documentos.",
            "Copie arquivo Zed para Documentos.",
            "Mova arquivo Logs para Downloads.",
            "Mova a pasta Vim para Documentos.",
            "Apague o arquivo Logs.",
        ):
            self.assertFalse(repete_a_dica(frase, DICA), frase)

    def test_comandos_de_apps_nao_sao_eco(self):
        for frase in ("Feche o Zed.", "Maximize o Chrome.", "Abra o Zed e maximize.", "Sim."):
            self.assertFalse(repete_a_dica(frase, DICA), frase)


if __name__ == "__main__":
    unittest.main()
