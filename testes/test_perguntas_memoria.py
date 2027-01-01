import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas import perguntas
from leonidas.banco import perguntas as banco


class TestMemoria(unittest.TestCase):
    def usar(self, trocas):
        self.enterContext(patch.object(perguntas, "lembrar", lambda: trocas))
        self.enterContext(patch.object(perguntas, "guardar", None))

    def perguntar(self, texto):
        enviado = []

        def postar(corpo, timeout):
            enviado.extend(corpo["messages"])
            return {"message": {"content": "Certo."}}

        perguntas.responder(texto, postar=postar)
        return [(m["role"], m["content"]) for m in enviado[1:]]

    def test_manda_as_trocas_anteriores(self):
        self.usar([("o que é uma api", "Uma interface.")])
        self.assertEqual(self.perguntar("fala mais"), [
            ("user", "o que é uma api"), ("assistant", "Uma interface."),
            ("user", "fala mais")])

    def test_exemplo_vai_explicado_e_sem_os_exemplos_anteriores(self):
        self.usar([("o que é uma api", "Uma interface."),
                   ("me dá um exemplo", "Uma interface.")])
        enviado = self.perguntar("Me dá um exemplo.")
        self.assertEqual([c for _, c in enviado[:-1]], ["o que é uma api", "Uma interface."])
        self.assertEqual(enviado[-1][1],
                         perguntas.PEDIDO_EXEMPLO.format(pedido="Me dá um exemplo."))

    def test_exemplo_com_detalhe_vai_como_foi_dito(self):
        self.usar([("o que é uma api", "Uma interface.")])
        pedido = "me dá o exemplo de uma api em Python"
        self.assertEqual(self.perguntar(pedido)[-1][1], pedido)

    def test_continuacao_so_com_conversa_recente(self):
        self.usar([])
        self.assertFalse(perguntas.parece_continuacao("me dá um exemplo"))
        self.usar([("a", "b")])
        self.assertTrue(perguntas.parece_continuacao("Me dá um exemplo."))
        self.assertFalse(perguntas.parece_continuacao("feche o zed"))

    def test_recentes_respeita_janela_limite_e_ordem(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "leonidas.db"
            with patch.object(banco.time, "time", return_value=0.0):
                banco.guardar("velha", "r", arquivo)
            with patch.object(banco.time, "time", return_value=1000.0):
                for nome in ("um", "dois", "três"):
                    banco.guardar(nome, "r", arquivo)
                self.assertEqual([p for p, _ in banco.recentes(600, 2, arquivo)],
                                 ["dois", "três"])
                self.assertEqual(len(banco.recentes(600, 9, arquivo)), 3)
