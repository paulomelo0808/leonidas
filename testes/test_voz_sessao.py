import unittest

from leonidas.encerrar import Encerrar
from leonidas.voz.sessao import (
    CONTINUA,
    ENCERRAR,
    SILENCIO,
    executar_sessao,
    executar_turno,
    rodar_com_ativacao,
)


def _ouvir_com(sequencia):
    itens = iter(sequencia)
    return lambda: next(itens)


class TestTurno(unittest.TestCase):
    def test_sem_fala_e_silencio_e_nao_processa(self):
        chamadas = []
        resultado = executar_turno(
            lambda: None, lambda p: "x", chamadas.append, chamadas.append
        )
        self.assertEqual(resultado, SILENCIO)
        self.assertEqual(chamadas, [])

    def test_alucinacao_conta_como_silencio(self):
        chamadas = []
        resultado = executar_turno(
            lambda: b"x", lambda p: "FIM!", chamadas.append, chamadas.append
        )
        self.assertEqual(resultado, SILENCIO)
        self.assertEqual(chamadas, [])

    def test_comando_fala_a_resposta_limpa(self):
        falados = []
        resultado = executar_turno(
            lambda: b"x", lambda p: "memória", lambda t: "RAM em 42%", falados.append
        )
        self.assertEqual(resultado, CONTINUA)
        self.assertEqual(falados, ["RAM em 42 por cento."])

    def test_encerrar_fala_a_despedida(self):
        falados = []

        def processar(texto):
            raise Encerrar("Até logo.")

        resultado = executar_turno(lambda: b"x", lambda p: "sair", processar, falados.append)
        self.assertEqual(resultado, ENCERRAR)
        self.assertEqual(falados, ["Até logo."])


class TestSessao(unittest.TestCase):
    def test_dois_comandos_e_depois_silencio(self):
        processados = []
        continua = executar_sessao(
            _ouvir_com([b"x", b"x", None]),
            lambda p: "oi",
            lambda t: processados.append(t) or "Ok.",
            lambda t: None,
        )
        self.assertTrue(continua)
        self.assertEqual(len(processados), 2)

    def test_encerrar_desliga(self):
        def processar(texto):
            raise Encerrar("Tchau.")

        continua = executar_sessao(
            _ouvir_com([b"x"]), lambda p: "sair", processar, lambda t: None
        )
        self.assertFalse(continua)


class TestRodarComAtivacao(unittest.TestCase):
    def test_ordem_dos_eventos(self):
        eventos = []
        ouvir = _ouvir_com([b"x", None, b"x"])

        def ouvir_registrando():
            eventos.append("ouvir")
            return ouvir()

        def processar(texto):
            eventos.append("processar")
            if eventos.count("processar") == 2:
                raise Encerrar("Tchau.")
            return "Ok."

        rodar_com_ativacao(
            lambda: eventos.append("aguardar"),
            ouvir_registrando,
            lambda p: "oi",
            processar,
            lambda t: eventos.append("falar:" + t),
        )
        self.assertEqual(
            eventos,
            [
                "aguardar", "falar:Sim?",
                "ouvir", "processar", "falar:Ok.",
                "ouvir",
                "aguardar", "falar:Sim?",
                "ouvir", "processar", "falar:Tchau.",
            ],
        )


if __name__ == "__main__":
    unittest.main()
