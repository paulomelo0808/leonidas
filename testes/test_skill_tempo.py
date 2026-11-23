import unittest
from unittest import mock

from leonidas import registry, router
import leonidas.skills  # noqa: F401
from leonidas.integracoes import clima

TEMPO = clima.Tempo(
    temperatura=27.4,
    sensacao=27.0,
    codigo=0,
    dias=(
        clima.Dia(codigo=80, maxima=31.0, minima=19.0, chuva=70),
        clima.Dia(codigo=3, maxima=29.8, minima=18.6, chuva=20),
    ),
)


def _com_tempo(tempo):
    return mock.patch("leonidas.skills.tempo.clima.buscar", return_value=tempo)


class TestSkills(unittest.TestCase):
    def test_agora(self):
        with _com_tempo(TEMPO):
            self.assertEqual(
                registry.executar("clima_agora", {}), "Agora faz 27 graus, céu limpo."
            )

    def test_chuva_sem_dia_vale_hoje(self):
        with _com_tempo(TEMPO):
            fala = registry.executar("clima_chuva", {"quando": None})
        self.assertIn("Hoje deve chover", fala)

    def test_chuva_de_amanha(self):
        with _com_tempo(TEMPO):
            fala = registry.executar("clima_chuva", {"quando": "amanha"})
        self.assertEqual(fala, "Amanhã a chance de chuva é de 20 por cento.")

    def test_previsao_de_amanha(self):
        with _com_tempo(TEMPO):
            fala = registry.executar("clima_previsao", {"quando": "amanha"})
        self.assertTrue(fala.startswith("Amanhã: máxima de 30"))

    def test_sem_internet_responde_sem_quebrar(self):
        erro = mock.patch(
            "leonidas.skills.tempo.clima.buscar", side_effect=clima.ErroClima("sem rede")
        )
        with erro:
            for nome, args in (
                ("clima_agora", {}),
                ("clima_chuva", {"quando": None}),
                ("clima_previsao", {"quando": "hoje"}),
            ):
                self.assertEqual(
                    registry.executar(nome, args), "Não consegui consultar o tempo agora."
                )


class TestRegras(unittest.TestCase):
    def casar(self, texto):
        intencao = router.interpretar(texto)
        return None if intencao is None else (intencao.skill, intencao.argumentos)

    def test_chuva(self):
        self.assertEqual(self.casar("Vai chover hoje?"), ("clima_chuva", {"quando": "hoje"}))
        self.assertEqual(self.casar("vai chover amanhã"), ("clima_chuva", {"quando": "amanha"}))
        self.assertEqual(self.casar("vai chover?"), ("clima_chuva", {"quando": None}))

    def test_previsao(self):
        self.assertEqual(
            self.casar("Qual a previsão do tempo para amanhã?"),
            ("clima_previsao", {"quando": "amanha"}),
        )
        self.assertEqual(self.casar("previsão do tempo"), ("clima_previsao", {"quando": None}))
        self.assertEqual(
            self.casar("como vai estar o tempo amanhã"), ("clima_previsao", {"quando": "amanha"})
        )

    def test_agora(self):
        for frase in (
            "como está o tempo",
            "como está o tempo agora?",
            "qual a temperatura",
            "que temperatura está fazendo",
            "quantos graus está fazendo",
        ):
            self.assertEqual(self.casar(frase), ("clima_agora", {}), frase)

    def test_nao_rouba_frases_de_outras_skills(self):
        self.assertNotEqual(
            (self.casar("qual a temperatura da cpu") or ("",))[0].startswith("clima"), True
        )
        self.assertNotEqual(
            (self.casar("como está a memória") or ("",))[0].startswith("clima"), True
        )
        self.assertIsNone(self.casar("o que é uma chuva ácida"))


if __name__ == "__main__":
    unittest.main()