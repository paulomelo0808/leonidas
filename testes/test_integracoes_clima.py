import json
import unittest

from leonidas.integracoes import clima
from leonidas.integracoes.clima import ErroClima

AMOSTRA = {
    "current": {"temperature_2m": 27.4, "apparent_temperature": 30.2, "weather_code": 0},
    "daily": {
        "time": ["2026-11-20", "2026-11-21"],
        "weather_code": [80, 3],
        "temperature_2m_max": [31.2, 29.8],
        "temperature_2m_min": [19.1, 18.6],
        "precipitation_probability_max": [70, 20],
    },
}


def _rede(dados):
    return lambda url, timeout: json.dumps(dados).encode()


class TestBuscar(unittest.TestCase):
    def test_url_tem_coordenadas_fuso_e_dois_dias(self):
        url = clima.montar_url(-16.73, -43.86)
        for trecho in ("latitude=-16.73", "longitude=-43.86", "timezone=auto", "forecast_days=2"):
            self.assertIn(trecho, url)

    def test_interpreta_a_resposta(self):
        tempo = clima.buscar(-16.73, -43.86, abrir=_rede(AMOSTRA))
        self.assertEqual(tempo.temperatura, 27.4)
        self.assertEqual(len(tempo.dias), 2)
        self.assertEqual(tempo.dias[0].chuva, 70)

    def test_repassa_o_timeout(self):
        visto = {}

        def abrir(url, timeout):
            visto["timeout"] = timeout
            return json.dumps(AMOSTRA).encode()

        clima.buscar(0, 0, timeout=3.5, abrir=abrir)
        self.assertEqual(visto["timeout"], 3.5)

    def test_chance_de_chuva_ausente_vira_none(self):
        dados = json.loads(json.dumps(AMOSTRA))
        dados["daily"]["precipitation_probability_max"] = [None, None]
        tempo = clima.buscar(0, 0, abrir=_rede(dados))
        self.assertIsNone(tempo.dias[0].chuva)

    def test_sem_internet_vira_erro_clima(self):
        def abrir(url, timeout):
            raise TimeoutError("sem rede")

        with self.assertRaises(ErroClima):
            clima.buscar(0, 0, abrir=abrir)

    def test_json_quebrado_vira_erro_clima(self):
        with self.assertRaises(ErroClima):
            clima.buscar(0, 0, abrir=lambda url, timeout: b"<html>")

    def test_resposta_sem_campos_vira_erro_clima(self):
        with self.assertRaises(ErroClima):
            clima.buscar(0, 0, abrir=_rede({"current": {}}))


class TestFalas(unittest.TestCase):
    def setUp(self):
        self.tempo = clima.interpretar(AMOSTRA)

    def test_agora_com_sensacao_diferente(self):
        self.assertEqual(
            clima.falar_agora(self.tempo),
            "Agora faz 27 graus, céu limpo. Sensação de 30 graus.",
        )

    def test_agora_sem_sensacao_quando_parecida(self):
        dados = json.loads(json.dumps(AMOSTRA))
        dados["current"]["apparent_temperature"] = 28.0
        self.assertEqual(
            clima.falar_agora(clima.interpretar(dados)), "Agora faz 27 graus, céu limpo."
        )

    def test_dia_de_hoje_e_de_amanha(self):
        self.assertEqual(
            clima.falar_dia(self.tempo.dias[0], "Hoje"),
            "Hoje: máxima de 31 e mínima de 19 graus, pancadas de chuva fracas, "
            "com 70 por cento de chance de chuva.",
        )
        self.assertEqual(
            clima.falar_dia(self.tempo.dias[1], "Amanhã"),
            "Amanhã: máxima de 30 e mínima de 19 graus, nublado, "
            "com 20 por cento de chance de chuva.",
        )

    def test_dia_sem_chance_de_chuva_omite_o_trecho(self):
        dia = clima.Dia(codigo=0, maxima=30, minima=20, chuva=None)
        self.assertNotIn("chuva", clima.falar_dia(dia, "Hoje"))

    def test_chuva_nas_tres_faixas(self):
        base = clima.Dia(codigo=0, maxima=30, minima=20, chuva=10)
        self.assertEqual(
            clima.falar_chuva(base, "Hoje"), "Hoje não deve chover, a chance é de 10 por cento."
        )
        self.assertEqual(
            clima.falar_chuva(self.tempo.dias[1], "Amanhã"),
            "Amanhã a chance de chuva é de 20 por cento.",
        )
        self.assertEqual(
            clima.falar_chuva(self.tempo.dias[0], "Hoje"),
            "Hoje deve chover, a chance é de 70 por cento. Leve o guarda-chuva.",
        )

    def test_codigo_desconhecido(self):
        self.assertEqual(clima.descricao(12345), "tempo indefinido")


if __name__ == "__main__":
    unittest.main()