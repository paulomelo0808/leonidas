import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho, perguntas
from leonidas.banco import conexao
from leonidas.banco import perguntas as banco
from leonidas.confirmacao import Confirmacao, Gerente
from leonidas.interface import comandos


class TestPerguntas(unittest.TestCase):
    def test_so_pergunta_ao_modelo_depois_do_sim(self):
        with mock.patch.object(despacho, "_gerente", Gerente()), \
                mock.patch.object(perguntas, "responder", return_value="É isto.") as responder:
            self.assertEqual(
                despacho.processar("o que é uma api", por_voz=True), perguntas.PERGUNTA)
            responder.assert_not_called()
            self.assertEqual(despacho.processar("pode", por_voz=True), "É isto.")
        responder.assert_called_once_with("o que é uma api", avisar=True)

    def test_nao_cancela_e_palavra_extra_nao_confirma_acoes(self):
        with mock.patch.object(despacho, "_gerente", Gerente()), \
                mock.patch.object(perguntas, "responder") as responder:
            despacho.processar("o que é uma api", por_voz=True)
            self.assertEqual(despacho.processar("não", por_voz=True), "Cancelado.")
        responder.assert_not_called()
        gerente, acao = Gerente(), mock.Mock()
        gerente.registrar(Confirmacao("Apago?", acao))
        gerente.resolver("manda", lambda _: False)
        acao.assert_not_called()

    def test_palavra_solta_e_comando_incompleto_nao_viram_pergunta(self):
        self.assertEqual(perguntas.propor("Fum"), "Não entendi.")
        self.assertEqual(perguntas.propor("move isso aí"), perguntas.DETALHE)

    def test_resposta_e_limpa_guardada_e_usa_o_modelo_local(self):
        postar = mock.Mock(return_value={
            "message": {"content": "<think>x</think>**Uma API** é um contrato.\n"}})
        with mock.patch.object(perguntas, "guardar") as guardar:
            self.assertEqual(
                perguntas.responder("o que é api", postar=postar), "Uma API é um contrato.")
        guardar.assert_called_once_with("o que é api", "Uma API é um contrato.")
        self.assertEqual(postar.call_args.args[0]["model"], perguntas.modelo())
        self.assertTrue(perguntas.URL.startswith("http://127.0.0.1:"))

    def test_ollama_desligado_explica(self):
        postar = mock.Mock(side_effect=ConnectionRefusedError)
        with self.assertLogs("leonidas.perguntas", "WARNING"):
            self.assertEqual(perguntas.responder("o que é api", postar=postar), perguntas.FALHA)

    def test_no_site_so_pergunta_vai_ao_modelo(self):
        with mock.patch.object(perguntas, "responder", return_value="r") as responder:
            self.assertEqual(comandos.preparar("o que é uma api")("o que é uma api"), "r")
        responder.assert_called_once_with("o que é uma api", postar=perguntas._postar, no_site=True)
        for texto in ("fecha o chrome", "sair", "move isso aí", "sim"):
            self.assertIsNone(comandos.preparar(texto), texto)

    def test_grava_no_banco(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "l.db"
            banco.guardar(" p ", "r", caminho)
            con = conexao.abrir(caminho)
            linha = con.execute("SELECT pergunta, resposta FROM perguntas").fetchone()
            con.close()
        self.assertEqual(tuple(linha), ("p", "r"))


if __name__ == "__main__":
    unittest.main()
