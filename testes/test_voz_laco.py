import unittest

from leonidas.encerrar import Encerrar
from leonidas.voz.laco import executar_ciclo, limpar_para_fala, rodar


class TestLimparParaFala(unittest.TestCase):
    def test_porcentagem_vira_por_cento(self):
        self.assertEqual(limpar_para_fala("RAM em 42%"), "ram em 42 por cento.")

    def test_tira_markdown(self):
        self.assertEqual(limpar_para_fala("**RAM**: 8 GB"), "ram: 8 gigabytes.")

    def test_lista_vira_frases(self):
        self.assertEqual(limpar_para_fala("- Chrome\n- Zed"), "Chrome. Zed.")

    def test_remove_bloco_de_codigo(self):
        texto = "Veja:\n```\nls -la\n```\nPronto"
        self.assertEqual(limpar_para_fala(texto), "Veja: Pronto.")

    def test_vazio(self):
        self.assertEqual(limpar_para_fala("  \n "), "")

    def test_mantem_pontuacao_existente(self):
        self.assertEqual(limpar_para_fala("Fechando Zed."), "Fechando Zed.")


class TestCiclo(unittest.TestCase):
    def test_ninguem_falou_nao_processa(self):
        chamadas = []
        continua = executar_ciclo(
            lambda: None, lambda p: "x", chamadas.append, chamadas.append
        )
        self.assertTrue(continua)
        self.assertEqual(chamadas, [])

    def test_transcricao_vazia_nao_processa(self):
        chamadas = []
        continua = executar_ciclo(
            lambda: b"x", lambda p: "  ", chamadas.append, chamadas.append
        )
        self.assertTrue(continua)
        self.assertEqual(chamadas, [])

    def test_fluxo_normal_fala_a_resposta_limpa(self):
        falados = []
        continua = executar_ciclo(
            lambda: b"x",
            lambda p: "quanta memória",
            lambda texto: "RAM em 42%",
            falados.append,
        )
        self.assertTrue(continua)
        self.assertEqual(falados, ["ram em 42 por cento."])

    def test_encerrar_fala_a_despedida_e_para(self):
        falados = []

        def processar(texto):
            raise Encerrar("Até logo.")

        continua = executar_ciclo(
            lambda: b"x", lambda p: "sair", processar, falados.append
        )
        self.assertFalse(continua)
        self.assertEqual(falados, ["Até logo."])

    def test_so_ouve_depois_de_falar(self):
        eventos = []
        chamadas = {"n": 0}

        def ouvir():
            eventos.append("ouvir")
            return b"x"

        def transcrever(pcm):
            eventos.append("transcrever")
            return "oi"

        def processar(texto):
            eventos.append("processar")
            chamadas["n"] += 1
            if chamadas["n"] == 2:
                raise Encerrar("Tchau.")
            return "Ok."

        def falar(texto):
            eventos.append("falar:" + texto)

        rodar(ouvir, transcrever, processar, falar)
        self.assertEqual(
            eventos,
            [
                "ouvir", "transcrever", "processar", "falar:Ok.",
                "ouvir", "transcrever", "processar", "falar:Tchau.",
            ],
        )


if __name__ == "__main__":
    unittest.main()
