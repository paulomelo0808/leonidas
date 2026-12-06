import re
import unittest

from leonidas.integracoes.spotify.frases import regras


def casar(frase: str):
    """Primeira regra que casa: (skill, parâmetros) ou None."""
    for padrao, nome in regras():
        achado = re.match(padrao, frase)
        if achado:
            return nome, {k: v for k, v in achado.groupdict().items() if v}
    return None


class FrasesSpotifyTest(unittest.TestCase):
    def test_tocar_musica(self):
        self.assertEqual(casar("toca legiao urbana"), ("spotify_tocar", {"consulta": "legiao urbana"}))
        self.assertEqual(casar("toca a musica wonderwall"), ("spotify_tocar", {"consulta": "wonderwall"}))
        self.assertEqual(casar("toca musica do djavan"), ("spotify_tocar", {"consulta": "djavan"}))
        self.assertEqual(casar("toca queen no spotify"), ("spotify_tocar", {"consulta": "queen"}))
        self.assertEqual(casar("bota pitty"), ("spotify_tocar", {"consulta": "pitty"}))

    def test_album_e_artista(self):
        self.assertEqual(casar("toca o album dois"), ("spotify_tocar_album", {"consulta": "dois"}))
        self.assertEqual(
            casar("toca o disco acustico mtv no spotify"),
            ("spotify_tocar_album", {"consulta": "acustico mtv"}),
        )
        self.assertEqual(
            casar("toca a banda legiao urbana"),
            ("spotify_tocar_artista", {"consulta": "legiao urbana"}),
        )
        self.assertEqual(casar("toca o artista djavan"), ("spotify_tocar_artista", {"consulta": "djavan"}))
        self.assertEqual(casar("toca musicas do djavan"), ("spotify_tocar_artista", {"consulta": "djavan"}))
        # no singular continua sendo uma faixa
        self.assertEqual(casar("toca musica do djavan"), ("spotify_tocar", {"consulta": "djavan"}))

    def test_exemplos_das_skills_novas_casam_com_a_regra(self):
        self.assertEqual(casar("toca o album dois")[0], "spotify_tocar_album")
        self.assertEqual(casar("toca a banda legiao urbana")[0], "spotify_tocar_artista")

    def test_retomar(self):
        for frase in ("toca", "toca a musica", "continua", "continua a musica", "da play", "play", "volta a tocar"):
            self.assertEqual(casar(frase), ("spotify_retomar", {}), frase)

    def test_pausar(self):
        for frase in ("pausa", "pausa a musica", "pause o spotify", "pare a musica", "para o som"):
            self.assertEqual(casar(frase), ("spotify_pausar", {}), frase)

    def test_proxima_e_anterior(self):
        for frase in (
            "proxima", "proximo", "proxima musica", "proximo som", "toca a proxima",
            "toca o proximo", "pula a musica", "passa para a proxima",
        ):
            self.assertEqual(casar(frase), ("spotify_proxima", {}), frase)
        for frase in ("anterior", "musica anterior", "volta pra musica anterior", "toca a anterior"):
            self.assertEqual(casar(frase), ("spotify_anterior", {}), frase)

    def test_volume(self):
        self.assertEqual(casar("volume em 40"), ("spotify_volume", {"valor": "40"}))
        self.assertEqual(casar("coloca o volume do spotify em 30"), ("spotify_volume", {"valor": "30"}))
        self.assertEqual(casar("volume no maximo"), ("spotify_volume", {"valor": "maximo"}))
        self.assertEqual(casar("aumenta o volume"), ("spotify_volume_mais", {}))
        self.assertEqual(casar("diminui o volume"), ("spotify_volume_menos", {}))
        self.assertEqual(casar("abaixa o volume da musica"), ("spotify_volume_menos", {}))

    def test_musica_atual(self):
        for frase in ("que musica e essa", "qual musica esta tocando", "o que esta tocando"):
            self.assertEqual(casar(frase), ("spotify_atual", {}), frase)

    def test_aceita_muleta_no_comeco_da_frase(self):
        self.assertEqual(casar("e continua"), ("spotify_retomar", {}))
        self.assertEqual(casar("ai pausa"), ("spotify_pausar", {}))
        self.assertEqual(casar("entao proxima musica"), ("spotify_proxima", {}))
        self.assertEqual(casar("e toca queen"), ("spotify_tocar", {"consulta": "queen"}))
        self.assertIsNone(casar("e"))

    def test_nao_rouba_outros_comandos(self):
        # "pare" sozinho encerra o Leo; navegação e anotações não podem virar Spotify.
        for frase in (
            "pare", "parar", "voltar", "proximo passo", "abra o spotify",
            "feche o spotify", "abra a pasta downloads", "como esta o tempo",
            "vai chover amanha", "maximize o chrome",
        ):
            achado = casar(frase)
            self.assertTrue(achado is None or not achado[0].startswith("spotify_"), (frase, achado))


if __name__ == "__main__":
    unittest.main()