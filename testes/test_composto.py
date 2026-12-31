import unittest
from unittest import mock

from leonidas import composto, despacho, registry
from leonidas.confirmacao import Gerente
from leonidas.interface import comandos


def skills(texto):
    pedidos = composto.dividir(texto)
    return pedidos and [i.skill for _, i in pedidos]


class TestComposto(unittest.TestCase):
    def test_divide_dois_pedidos(self):
        self.assertEqual(skills("Mostre a memória e como está o tempo?"),
                         ["status", "clima_agora"])
        self.assertEqual(skills("abra o spotify e depois o que tenho hoje"),
                         ["abrir_app", "agenda"])

    def test_nao_divide_nomes_nem_texto_ditado(self):
        for frase in ("toca Chitãozinho e Xororó", "repita bom dia e como vai",
                      "mostre a memória", "mostre a memória e sei lá"):
            with self.subTest(frase=frase):
                self.assertIsNone(composto.dividir(frase))

    def test_responde_os_dois_na_ordem(self):
        with mock.patch.object(despacho, "_gerente", Gerente()), \
                mock.patch.object(registry, "executar", side_effect=["Um.", "Dois."]):
            resposta = despacho.processar(
                "mostre a memória e como está o tempo", por_voz=True)
        self.assertEqual(resposta, "Um. Dois.")

    def test_com_acao_destrutiva_nada_roda(self):
        with mock.patch.object(despacho, "_gerente", Gerente()), \
                mock.patch.object(registry, "executar") as executar:
            resposta = despacho.processar(
                "mostre a memória e feche o chrome", por_voz=True)
        self.assertEqual(resposta, composto.RECUSA)
        executar.assert_not_called()

    def test_no_site_todos_os_pedidos_precisam_ser_permitidos(self):
        self.assertIsNone(comandos.preparar("mostre a memória e feche o chrome"))
        self.assertIsNone(comandos.preparar("mostre a memória e pausa a música"))
        with mock.patch.object(registry, "executar", side_effect=["Um.", "Dois."]):
            responder = comandos.preparar("mostre a memória e como está o tempo")
            self.assertEqual(responder(""), "Um. Dois.")


if __name__ == "__main__":
    unittest.main()
