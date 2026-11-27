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
        self.assertEqual(falados, ["ram em 42 por cento."])

    def test_encerrar_fala_a_despedida(self):
        falados = []

        def processar(texto):
            raise Encerrar("Até logo.")

        resultado = executar_turno(lambda: b"x", lambda p: "sair", processar, falados.append)
        self.assertEqual(resultado, ENCERRAR)
        self.assertEqual(falados, ["Até logo."])


class TestSessao(unittest.TestCase):
    def sessao(self, falas, aguardando=lambda: False):
        ouvidas = []
        processados = []

        def ouvir():
            ouvidas.append(1)
            return next(falas)

        continua = executar_sessao(
            ouvir,
            lambda p: "oi",
            lambda t: processados.append(t) or "Ok.",
            lambda t: None,
            aguardando,
        )
        return continua, len(ouvidas), len(processados)

    def test_uma_pergunta_encerra_a_sessao(self):
        continua, ouvidas, processados = self.sessao(iter([b"x", b"x"]))
        self.assertTrue(continua)
        self.assertEqual((ouvidas, processados), (1, 1))

    def test_silencio_encerra_a_sessao(self):
        continua, ouvidas, processados = self.sessao(iter([None, b"x"]))
        self.assertTrue(continua)
        self.assertEqual((ouvidas, processados), (1, 0))

    def test_encerrar_desliga(self):
        def processar(texto):
            raise Encerrar("Tchau.")

        continua = executar_sessao(
            _ouvir_com([b"x"]), lambda p: "sair", processar, lambda t: None
        )
        self.assertFalse(continua)

    def test_continua_enquanto_o_leo_espera_uma_resposta(self):
        pendencias = iter([True, False])  # depois da 1ª resposta espera; da 2ª, não
        continua, ouvidas, processados = self.sessao(
            iter([b"x", b"x", b"x"]), aguardando=lambda: next(pendencias)
        )
        self.assertTrue(continua)
        self.assertEqual((ouvidas, processados), (2, 2))

    def test_pergunta_pendente_sem_resposta_encerra_no_silencio(self):
        continua, ouvidas, processados = self.sessao(
            iter([b"x", None]), aguardando=lambda: True
        )
        self.assertTrue(continua)
        self.assertEqual((ouvidas, processados), (2, 1))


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
                # 1ª ativação: uma pergunta, uma resposta, fim da sessão
                "aguardar", "falar:Sim?",
                "ouvir", "processar", "falar:Ok.",
                # 2ª ativação: silêncio, fim da sessão
                "aguardar", "falar:Sim?",
                "ouvir",
                # 3ª ativação: desligar
                "aguardar", "falar:Sim?",
                "ouvir", "processar", "falar:Tchau.",
            ],
        )

    def test_confirmacao_pendente_ganha_mais_um_turno(self):
        eventos = []
        pendencias = iter([True, False])  # depois da pergunta espera; depois do "sim", não

        def processar(texto):
            eventos.append("processar")
            n = eventos.count("processar")
            if n == 3:
                raise Encerrar("Tchau.")
            return "Fechar 3 janelas?" if n == 1 else "Fechando."

        rodar_com_ativacao(
            lambda: eventos.append("aguardar"),
            _ouvir_com([b"x", b"x", b"x"]),
            lambda p: "oi",
            processar,
            lambda t: eventos.append("falar:" + t),
            aguardando=lambda: next(pendencias, False),
        )
        self.assertEqual(
            eventos,
            [
                # 1ª ativação: o Leo pergunta, a pessoa responde, fim da sessão
                "aguardar", "falar:Sim?",
                "processar", "falar:Fechar 3 janelas?",
                "processar", "falar:Fechando.",
                # 2ª ativação: desligar
                "aguardar", "falar:Sim?",
                "processar", "falar:Tchau.",
            ],
        )


if __name__ == "__main__":
    unittest.main()