import unittest
from types import SimpleNamespace
from unittest import mock

from leonidas.integracoes.spotify import autenticacao, cliente, ouvindo
from leonidas.skills import spotify as sk

CONFIG = {
    "spotify.timeout_s": 8,
    "spotify.volume_passo": 10,
    "spotify.espera_abrir_s": 0,
}
LEITOR = SimpleNamespace(atual=lambda: SimpleNamespace(valor=CONFIG.__getitem__))
FAIXA = {"name": "Pais e Filhos", "artists": [{"name": "Legião Urbana"}]}


class Falso:
    """Cliente Spotify falso: nunca toca música de verdade."""

    def __init__(self, volume=50, falhas=0, atual=None):
        self.chamadas = []
        self.volume = volume
        self.falhas = falhas
        self._atual = atual

    def _passo(self, nome, *args):
        self.chamadas.append((nome, *args))
        if self.falhas:
            self.falhas -= 1
            raise cliente.ErroSemDispositivo("Não há Spotify aberto em nenhum dispositivo.")

    def tocar_faixa(self, consulta):
        self._passo("tocar_faixa", consulta)
        return FAIXA

    def tocar_album(self, consulta):
        self._passo("tocar_album", consulta)
        return {"name": "Dois", "artists": [{"name": "Legião Urbana"}]}

    def tocar_artista(self, consulta):
        self._passo("tocar_artista", consulta)
        return {"name": "Legião Urbana"}

    def tocar(self, uri=None):
        self._passo("tocar")

    def pausar(self):
        self._passo("pausar")

    def proxima(self):
        self._passo("proxima")

    def anterior(self):
        self._passo("anterior")

    def definir_volume(self, valor):
        self._passo("definir_volume", valor)

    def volume_atual(self):
        return self.volume

    def descrever_atual(self):
        return self._atual


class SkillSpotifyTest(unittest.TestCase):
    def setUp(self):
        ouvindo.controle._pausou = False
        self.addCleanup(setattr, ouvindo.controle, "_pausou", False)
        for alvo in (
            mock.patch.object(sk, "leitor", LEITOR),
            mock.patch.object(sk.time, "sleep"),
        ):
            alvo.start()
            self.addCleanup(alvo.stop)

    def com(self, falso, abre=True):
        abrir = mock.Mock(return_value=abre)
        for alvo in (
            mock.patch.object(sk, "_cliente", return_value=falso),
            mock.patch.object(sk, "_abrir_spotify", abrir),
        ):
            alvo.start()
            self.addCleanup(alvo.stop)
        return abrir

    def test_tocar_diz_faixa_e_artista(self):
        falso = Falso()
        self.com(falso)
        self.assertEqual(sk.spotify_tocar("pais e filhos"), "Tocando Pais e Filhos, de Legião Urbana.")
        self.assertEqual(falso.chamadas, [("tocar_faixa", "pais e filhos")])

    def test_tocar_palavra_generica_retoma(self):
        falso = Falso()
        self.com(falso)
        self.assertEqual(sk.spotify_tocar("musica"), "Retomando.")
        self.assertEqual(falso.chamadas, [("tocar",)])

    def test_tocar_abre_o_spotify_se_estiver_fechado(self):
        falso = Falso(falhas=1)
        abrir = self.com(falso)
        self.assertEqual(sk.spotify_tocar("queen"), "Tocando Pais e Filhos, de Legião Urbana.")
        abrir.assert_called_once()
        self.assertEqual(len(falso.chamadas), 2)

    def test_tocar_desiste_se_o_spotify_nao_abre(self):
        abrir = self.com(Falso(falhas=9), abre=False)
        self.assertEqual(sk.spotify_tocar("queen"), "Não há Spotify aberto em nenhum dispositivo.")
        abrir.assert_called_once()

    def test_tocar_desiste_depois_do_tempo_de_espera(self):
        self.com(Falso(falhas=99))
        self.assertEqual(sk.spotify_tocar("queen"), "Não há Spotify aberto em nenhum dispositivo.")

    def test_tocar_album(self):
        falso = Falso()
        self.com(falso)
        self.assertEqual(sk.spotify_tocar_album(" dois "), "Tocando o álbum Dois, de Legião Urbana.")
        self.assertEqual(falso.chamadas, [("tocar_album", "dois")])

    def test_tocar_artista(self):
        falso = Falso()
        self.com(falso)
        self.assertEqual(sk.spotify_tocar_artista("legiao urbana"), "Tocando Legião Urbana.")
        self.assertEqual(falso.chamadas, [("tocar_artista", "legiao urbana")])

    def test_album_abre_o_spotify_se_estiver_fechado(self):
        falso = Falso(falhas=1)
        abrir = self.com(falso)
        self.assertEqual(sk.spotify_tocar_album("dois"), "Tocando o álbum Dois, de Legião Urbana.")
        abrir.assert_called_once()

    def test_pausar_nao_abre_o_spotify(self):
        abrir = self.com(Falso(falhas=1))
        self.assertEqual(sk.spotify_pausar(), "Não há Spotify aberto em nenhum dispositivo.")
        abrir.assert_not_called()

    def test_pausar_proxima_anterior(self):
        falso = Falso()
        self.com(falso)
        self.assertEqual(sk.spotify_pausar(), "Pausado.")
        self.assertEqual(sk.spotify_proxima(), "Próxima.")
        self.assertEqual(sk.spotify_anterior(), "Anterior.")
        self.assertEqual([c[0] for c in falso.chamadas], ["pausar", "proxima", "anterior"])

    def test_volume_absoluto_e_palavras(self):
        falso = Falso()
        self.com(falso)
        self.assertEqual(sk.spotify_volume("40"), "Volume em 40.")
        self.assertEqual(sk.spotify_volume("maximo"), "Volume em 100.")
        self.assertEqual(sk.spotify_volume("metade"), "Volume em 50.")
        self.assertEqual([c[1] for c in falso.chamadas], [40, 100, 50])

    def test_volume_relativo_respeita_os_limites(self):
        falso = Falso(volume=95)
        self.com(falso)
        self.assertEqual(sk.spotify_volume_mais(), "Volume em 100.")
        falso.volume = 5
        self.assertEqual(sk.spotify_volume_menos(), "Volume em 0.")

    def test_volume_relativo_sem_dispositivo(self):
        self.com(Falso(volume=None))
        self.assertEqual(sk.spotify_volume_mais(), "Não há Spotify aberto em nenhum dispositivo.")

    def test_musica_atual(self):
        self.com(Falso(atual="Pais e Filhos, de Legião Urbana"))
        self.assertEqual(sk.spotify_atual(), "Pais e Filhos, de Legião Urbana")
        self.com(Falso(atual=None))
        self.assertEqual(sk.spotify_atual(), "Não há nada tocando.")

    def test_pausar_com_a_musica_ja_pausada_pelo_leo(self):
        falso = Falso()
        self.com(falso)
        ouvindo.controle._pausou = True
        self.assertEqual(sk.spotify_pausar(), "Pausado.")
        self.assertEqual(falso.chamadas, [])
        self.assertFalse(ouvindo.controle._pausou)

    def test_proxima_com_a_musica_pausada_pelo_leo_volta_a_tocar(self):
        falso = Falso()
        self.com(falso)
        ouvindo.controle._pausou = True
        self.assertEqual(sk.spotify_proxima(), "Próxima.")
        self.assertEqual([c[0] for c in falso.chamadas], ["proxima", "tocar"])
        self.assertFalse(ouvindo.controle._pausou)

    def test_tocar_cancela_a_retomada_automatica(self):
        self.com(Falso())
        ouvindo.controle._pausou = True
        sk.spotify_tocar("queen")
        self.assertFalse(ouvindo.controle._pausou)

    def test_erro_de_autorizacao_vira_frase(self):
        erro = autenticacao.ErroSpotify("Spotify ainda não autorizado. Execute a autenticação primeiro.")
        with mock.patch.object(sk, "_cliente", side_effect=erro):
            self.assertEqual(sk.spotify_pausar(), str(erro))


if __name__ == "__main__":
    unittest.main()