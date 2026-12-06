import unittest
from unittest import mock

from leonidas.integracoes.spotify import autenticacao, cliente

ALBUM = {"uri": "spotify:album:1", "name": "Dois", "artists": [{"name": "Legião Urbana"}]}
ARTISTA = {"uri": "spotify:artist:9", "name": "Legião Urbana"}
FAIXA = {"uri": "spotify:track:5", "name": "Pais e Filhos", "artists": []}


class BuscaTest(unittest.TestCase):
    def setUp(self):
        with mock.patch.object(cliente, "obter", return_value="id-falso"):
            self.spotify = cliente.SpotifyCliente()

    def com_respostas(self, *respostas):
        alvo = mock.patch.object(
            cliente.SpotifyCliente, "requisitar", side_effect=list(respostas)
        )
        simulado = alvo.start()
        self.addCleanup(alvo.stop)
        return simulado

    def test_tocar_album_busca_e_toca_o_contexto(self):
        requisitar = self.com_respostas({"albums": {"items": [ALBUM]}}, None)
        self.assertEqual(self.spotify.tocar_album("dois"), ALBUM)
        busca, toque = requisitar.call_args_list
        self.assertEqual(busca.args, ("GET", "search"))
        self.assertEqual(busca.kwargs["parametros"]["type"], "album")
        self.assertEqual(
            toque,
            mock.call("PUT", "me/player/play", dados={"context_uri": "spotify:album:1"}),
        )

    def test_tocar_artista_busca_e_toca_o_contexto(self):
        requisitar = self.com_respostas({"artists": {"items": [ARTISTA]}}, None)
        self.assertEqual(self.spotify.tocar_artista("legiao urbana"), ARTISTA)
        busca, toque = requisitar.call_args_list
        self.assertEqual(busca.kwargs["parametros"]["type"], "artist")
        self.assertEqual(
            toque,
            mock.call("PUT", "me/player/play", dados={"context_uri": "spotify:artist:9"}),
        )

    def test_tocar_faixa_continua_tocando_a_faixa(self):
        requisitar = self.com_respostas({"tracks": {"items": [FAIXA]}}, None)
        self.assertEqual(self.spotify.tocar_faixa("pais e filhos"), FAIXA)
        self.assertEqual(
            requisitar.call_args_list[1],
            mock.call("PUT", "me/player/play", dados={"uris": ["spotify:track:5"]}),
        )

    def test_sem_resultado_avisa(self):
        self.com_respostas({"albums": {"items": []}})
        with self.assertRaisesRegex(autenticacao.ErroSpotify, "Nenhum álbum"):
            self.spotify.tocar_album("zzz")

    def test_consulta_vazia(self):
        for metodo in (self.spotify.tocar_album, self.spotify.tocar_artista, self.spotify.tocar_faixa):
            with self.assertRaises(autenticacao.ErroSpotify):
                metodo("  ")

    def test_limite_da_busca_respeita_o_maximo(self):
        requisitar = self.com_respostas({"tracks": {"items": []}})
        self.spotify.buscar_faixa("x", limite=50)
        self.assertEqual(requisitar.call_args.kwargs["parametros"]["limit"], 10)


if __name__ == "__main__":
    unittest.main()
