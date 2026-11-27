import unittest

from leonidas.integracoes.spotify.ouvindo import PausaAoOuvir


class PlayerFalso:
    def __init__(self, tocando=True, pausa_ok=True):
        self.tocando = tocando
        self.pausa_ok = pausa_ok
        self.chamadas = []

    def esta_tocando(self):
        return self.tocando

    def pausar(self):
        self.chamadas.append("pausar")
        if self.pausa_ok:
            self.tocando = False
        return self.pausa_ok

    def retomar(self):
        self.chamadas.append("retomar")
        self.tocando = True
        return True


class PausaAoOuvirTest(unittest.TestCase):
    def criar(self, player, ligado=True):
        return PausaAoOuvir(player, lambda: ligado)

    def test_pausa_ao_ativar_e_retoma_ao_voltar(self):
        player = PlayerFalso()
        controle = self.criar(player)
        controle.ao_ativar()
        controle.ao_voltar()
        self.assertEqual(player.chamadas, ["pausar", "retomar"])

    def test_nao_mexe_se_nao_estava_tocando(self):
        player = PlayerFalso(tocando=False)
        controle = self.criar(player)
        controle.ao_ativar()
        controle.ao_voltar()
        self.assertEqual(player.chamadas, [])

    def test_desligado_nao_faz_nada(self):
        player = PlayerFalso()
        controle = self.criar(player, ligado=False)
        controle.ao_ativar()
        controle.ao_voltar()
        self.assertEqual(player.chamadas, [])

    def test_nao_retoma_se_a_pessoa_ja_voltou_a_tocar(self):
        player = PlayerFalso()
        controle = self.criar(player)
        controle.ao_ativar()
        player.tocando = True  # a pessoa deu play por conta própria
        controle.ao_voltar()
        self.assertEqual(player.chamadas, ["pausar"])

    def test_pausa_que_falhou_nao_gera_retomada(self):
        player = PlayerFalso(pausa_ok=False)
        controle = self.criar(player)
        controle.ao_ativar()
        controle.ao_voltar()
        self.assertEqual(player.chamadas, ["pausar"])

    def test_cancelar_avisa_e_impede_a_retomada(self):
        player = PlayerFalso()
        controle = self.criar(player)
        self.assertFalse(controle.cancelar())
        controle.ao_ativar()
        self.assertTrue(controle.cancelar())
        controle.ao_voltar()
        self.assertEqual(player.chamadas, ["pausar"])

    def test_falha_do_player_nao_derruba_a_voz(self):
        class Quebrado(PlayerFalso):
            def esta_tocando(self):
                raise RuntimeError("sem dbus")

        controle = self.criar(Quebrado())
        with self.assertLogs("leonidas.integracoes.spotify.ouvindo", "WARNING"):
            controle.ao_ativar()
        controle.ao_voltar()


if __name__ == "__main__":
    unittest.main()