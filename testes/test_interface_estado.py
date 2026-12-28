import unittest
from unittest import mock

from leonidas.dispositivo.display import com_estado, falar_com_rosto
from leonidas.encerrar import Encerrar
from leonidas.interface.estado import (
    HISTORICO_MAXIMO, TEXTO_MAXIMO, DisplayComEstado, Publicador,
)
from leonidas.voz.sessao import rodar_com_ativacao


class Fim(Exception):
    pass


def so_estado(vistos):
    def assinante(tipo, campos):
        if tipo == "estado":
            vistos.append(campos["estado"])

    return assinante


class TestConversa(unittest.TestCase):
    def test_registra_pedido_e_resposta_e_avisa(self):
        vistos = []
        publicador = Publicador()
        publicador.assinar(lambda tipo, campos: vistos.append((tipo, campos)))
        self.assertEqual(publicador.conversa(lambda t: "Pronto.")("abre o chrome"), "Pronto.")
        self.assertEqual(vistos, [
            ("transcricao", {"id": 1, "origem": "voz", "texto": "abre o chrome"}),
            ("resposta", {"id": 1, "texto": "Pronto."}),
        ])
        [item] = publicador.historico()
        self.assertEqual((item["texto"], item["resposta"]), ("abre o chrome", "Pronto."))

    def test_despedida_entra_no_historico_e_o_sinal_segue(self):
        publicador = Publicador()
        with self.assertRaises(Encerrar):
            publicador.conversa(mock.Mock(side_effect=Encerrar("Até logo.")))("sair")
        self.assertEqual(publicador.historico()[0]["resposta"], "Até logo.")

    def test_historico_tem_limite(self):
        publicador = Publicador()
        processar = publicador.conversa(lambda texto: "x" * 5000)
        for numero in range(HISTORICO_MAXIMO + 3):
            processar(str(numero))
        historico = publicador.historico()
        self.assertEqual(len(historico), HISTORICO_MAXIMO)
        self.assertEqual(historico[0]["texto"], "3")
        self.assertEqual(len(historico[0]["resposta"]), TEXTO_MAXIMO)


class TestPublicador(unittest.TestCase):
    def test_avisa_so_quando_muda(self):
        vistos = []
        publicador = Publicador()
        publicador.assinar(so_estado(vistos))
        for estado in ("ocioso", "ouvindo", "ouvindo", "falando"):
            publicador.publicar(estado)
        self.assertEqual(vistos, ["ouvindo", "falando"])
        self.assertEqual(publicador.estado, "falando")

    def test_cancelar_para_de_avisar(self):
        vistos = []
        publicador = Publicador()
        publicador.assinar(so_estado(vistos))()
        publicador.publicar("ouvindo")
        self.assertEqual(vistos, [])

    def test_assinante_com_erro_nao_atrapalha_os_outros(self):
        vistos = []
        publicador = Publicador()
        publicador.assinar(mock.Mock(side_effect=OSError))
        publicador.assinar(so_estado(vistos))
        with self.assertLogs("leonidas.interface.estado", "ERROR"):
            publicador.publicar("ouvindo")
        self.assertEqual(vistos, ["ouvindo"])


class TestDisplayComEstado(unittest.TestCase):
    def test_repassa_tudo_ao_display_e_ignora_expressoes(self):
        real, publicador = mock.Mock(), Publicador()
        display = DisplayComEstado(real, publicador)
        display.estado("falando")
        display.estado("feliz")
        display.tela("t", "x")
        self.assertEqual(publicador.estado, "falando")
        self.assertEqual(real.estado.call_args_list, [mock.call("falando"), mock.call("feliz")])
        real.tela.assert_called_once_with("t", "x")

    def test_sequencia_de_uma_conversa_por_voz(self):
        vistos = []
        publicador = Publicador()
        publicador.publicar("processando")  # como na carga dos modelos
        publicador.assinar(so_estado(vistos))
        display = DisplayComEstado(mock.Mock(), publicador)
        ativacoes = iter([None])

        def aguardar():
            if next(ativacoes, Fim) is Fim:
                raise Fim

        with self.assertRaises(Fim):
            rodar_com_ativacao(
                com_estado(display, "neutro", aguardar),
                com_estado(display, "ouvindo", lambda: b"audio"),
                com_estado(display, "pensando", lambda pcm: "status"),
                lambda texto: "Tudo certo.",
                falar_com_rosto(display, lambda texto: None, lambda: "feliz"),
            )
        self.assertEqual(
            vistos,
            ["ocioso", "falando", "ouvindo", "processando", "falando", "ocioso"],
        )


if __name__ == "__main__":
    unittest.main()
