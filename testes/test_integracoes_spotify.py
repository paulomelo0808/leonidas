import base64
import hashlib
import json
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

from leonidas.integracoes.spotify import autenticacao, armazenamento


class TestAutenticacao(unittest.TestCase):
    def test_pkce_gera_verifier_e_challenge_correspondentes(self):
        verifier, challenge = autenticacao.gerar_pkce()

        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        esperado = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

        self.assertGreaterEqual(len(verifier), 43)
        self.assertLessEqual(len(verifier), 128)
        self.assertEqual(challenge, esperado)

    def test_state_e_gerado(self):
        primeiro = autenticacao.gerar_state()
        segundo = autenticacao.gerar_state()

        self.assertTrue(primeiro)
        self.assertNotEqual(primeiro, segundo)

    def test_url_de_autorizacao_contem_parametros_oauth(self):
        url = autenticacao.montar_url_autorizacao("client-teste", "challenge", "state")
        parametros = parse_qs(urlparse(url).query)

        self.assertEqual(parametros["client_id"], ["client-teste"])
        self.assertEqual(parametros["response_type"], ["code"])
        self.assertEqual(parametros["redirect_uri"], [autenticacao.REDIRECT_URI])
        self.assertEqual(parametros["code_challenge_method"], ["S256"])
        self.assertEqual(parametros["code_challenge"], ["challenge"])
        self.assertEqual(parametros["state"], ["state"])
        self.assertIn("user-modify-playback-state", parametros["scope"][0])

    def test_client_id_vazio_e_rejeitado(self):
        with self.assertRaises(autenticacao.ErroSpotify):
            autenticacao.montar_url_autorizacao(" ", "challenge", "state")

    def test_callback_valido_retorna_codigo(self):
        parametros = {"code": ["codigo-teste"], "state": ["estado-correto"]}

        codigo = autenticacao.validar_callback(parametros, "estado-correto")

        self.assertEqual(codigo, "codigo-teste")

    def test_callback_com_state_invalido_e_rejeitado(self):
        parametros = {"code": ["codigo-teste"], "state": ["estado-errado"]}

        with self.assertRaises(autenticacao.ErroSpotify):
            autenticacao.validar_callback(parametros, "estado-correto")

    def test_callback_com_autorizacao_recusada_e_rejeitado(self):
        parametros = {"error": ["access_denied"], "state": ["estado-correto"]}

        with self.assertRaises(autenticacao.ErroSpotify):
            autenticacao.validar_callback(parametros, "estado-correto")

    def test_callback_sem_codigo_e_rejeitado(self):
        parametros = {"state": ["estado-correto"]}

        with self.assertRaises(autenticacao.ErroSpotify):
            autenticacao.validar_callback(parametros, "estado-correto")

    def test_troca_codigo_envia_dados_oauth(self):
        visto = {}

        def postar(url, dados):
            visto.update(url=url, dados=dados)
            return {"access_token": "access-teste", "refresh_token": "refresh-teste"}

        resposta = autenticacao.trocar_codigo(
            "client-teste", "codigo-teste", "verifier-teste", postar=postar
        )

        self.assertEqual(visto["url"], autenticacao.URL_TOKEN)
        self.assertEqual(visto["dados"]["grant_type"], "authorization_code")
        self.assertEqual(visto["dados"]["client_id"], "client-teste")
        self.assertEqual(visto["dados"]["code"], "codigo-teste")
        self.assertEqual(visto["dados"]["code_verifier"], "verifier-teste")
        self.assertEqual(resposta["access_token"], "access-teste")

    def test_troca_codigo_rejeita_resposta_sem_tokens(self):
        with self.assertRaises(autenticacao.ErroSpotify):
            autenticacao.trocar_codigo(
                "client", "codigo", "verifier",
                postar=lambda url, dados: {"access_token": "sem-refresh"},
            )

    def test_renovacao_envia_refresh_token(self):
        visto = {}

        def postar(url, dados):
            visto.update(url=url, dados=dados)
            return {"access_token": "novo-access"}

        resposta = autenticacao.renovar_token(
            "client-teste", "refresh-teste", postar=postar
        )

        self.assertEqual(visto["url"], autenticacao.URL_TOKEN)
        self.assertEqual(visto["dados"]["grant_type"], "refresh_token")
        self.assertEqual(visto["dados"]["refresh_token"], "refresh-teste")
        self.assertEqual(resposta["access_token"], "novo-access")

    def test_renovacao_rejeita_resposta_sem_access_token(self):
        with self.assertRaises(autenticacao.ErroSpotify):
            autenticacao.renovar_token(
                "client", "refresh",
                postar=lambda url, dados: {},
            )


class TestArmazenamento(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.diretorio = Path(self.temp.name) / "leonidas"
        self.arquivo = self.diretorio / "spotify_tokens.json"

        self.patch_diretorio = mock.patch.object(
            armazenamento, "DIRETORIO", self.diretorio
        )
        self.patch_arquivo = mock.patch.object(
            armazenamento, "ARQUIVO_TOKENS", self.arquivo
        )
        self.patch_diretorio.start()
        self.patch_arquivo.start()

    def tearDown(self):
        self.patch_arquivo.stop()
        self.patch_diretorio.stop()
        self.temp.cleanup()

    def test_arquivo_inexistente_retorna_none(self):
        self.assertIsNone(armazenamento.carregar())

    def test_salva_e_carrega_tokens(self):
        tokens = {
            "access_token": "access-falso",
            "refresh_token": "refresh-falso",
            "expires_in": 3600,
        }

        armazenamento.salvar(tokens)

        self.assertEqual(armazenamento.carregar(), tokens)

    def test_diretorio_tem_permissao_restrita(self):
        armazenamento.salvar({"refresh_token": "refresh-falso"})

        permissao = stat.S_IMODE(self.diretorio.stat().st_mode)

        self.assertEqual(permissao, 0o700)

    def test_arquivo_tem_permissao_restrita(self):
        armazenamento.salvar({"refresh_token": "refresh-falso"})

        permissao = stat.S_IMODE(self.arquivo.stat().st_mode)

        self.assertEqual(permissao, 0o600)

    def test_rejeita_tokens_sem_refresh_token(self):
        with self.assertRaises(armazenamento.ErroArmazenamentoSpotify):
            armazenamento.salvar({"access_token": "access-falso"})

    def test_rejeita_formato_invalido_ao_salvar(self):
        with self.assertRaises(armazenamento.ErroArmazenamentoSpotify):
            armazenamento.salvar("tokens")

    def test_rejeita_arquivo_json_invalido(self):
        self.diretorio.mkdir(parents=True)
        self.arquivo.write_text("{json quebrado", encoding="utf-8")

        with self.assertRaises(armazenamento.ErroArmazenamentoSpotify):
            armazenamento.carregar()

    def test_rejeita_arquivo_sem_refresh_token(self):
        self.diretorio.mkdir(parents=True)
        self.arquivo.write_text(
            json.dumps({"access_token": "access-falso"}),
            encoding="utf-8",
        )

        with self.assertRaises(armazenamento.ErroArmazenamentoSpotify):
            armazenamento.carregar()


if __name__ == "__main__":
    unittest.main()


class TestClienteSpotify(unittest.TestCase):
    def setUp(self):
        self.cliente = object.__new__(
            __import__(
                "leonidas.integracoes.spotify.cliente",
                fromlist=["SpotifyCliente"],
            ).SpotifyCliente
        )
        self.requisicoes = []
        self.cliente.requisitar = lambda *args, **kwargs: self.requisicoes.append(
            (args, kwargs)
        )

    def test_tocar_faixa_envia_lista_de_uris(self):
        self.cliente.tocar("spotify:track:123")

        self.assertEqual(
            self.requisicoes[0],
            (("PUT", "me/player/play"), {"dados": {"uris": ["spotify:track:123"]}}),
        )

    def test_tocar_album_envia_context_uri(self):
        self.cliente.tocar("spotify:album:123")

        self.assertEqual(
            self.requisicoes[0][1]["dados"],
            {"context_uri": "spotify:album:123"},
        )

    def test_tocar_playlist_envia_context_uri(self):
        self.cliente.tocar("spotify:playlist:123")

        self.assertEqual(
            self.requisicoes[0][1]["dados"],
            {"context_uri": "spotify:playlist:123"},
        )

    def test_tocar_sem_uri_reproduz_dispositivo_atual(self):
        self.cliente.tocar()

        self.assertEqual(
            self.requisicoes[0],
            (("PUT", "me/player/play"), {"dados": None}),
        )

    def test_uri_invalida_e_rejeitada_sem_requisicao(self):
        from leonidas.integracoes.spotify.autenticacao import ErroSpotify

        with self.assertRaises(ErroSpotify):
            self.cliente.tocar("https://exemplo.com/musica")

        self.assertEqual(self.requisicoes, [])
