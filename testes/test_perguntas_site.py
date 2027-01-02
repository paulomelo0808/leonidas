import unittest
import urllib.error
from unittest.mock import patch

from leonidas import perguntas
from leonidas.interface import comandos

CODIGO = "Assim:\n```python\ndef ola_mundo():\n    return 1\n```"


class TestSite(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(perguntas, "guardar", None))
        self.enterContext(patch.object(perguntas, "lembrar", None))
        self.enterContext(patch.object(perguntas, "modelo", return_value="comum"))
        self.enterContext(patch.object(perguntas, "modelo_codigo", return_value="coder"))
        self.corpos = []

    def postar(self, corpo, timeout):
        self.corpos.append((corpo, timeout))
        return {"message": {"content": CODIGO}}

    def test_site_mantem_o_codigo_e_a_voz_continua_curta(self):
        self.assertEqual(perguntas.responder_no_site("escreva um código", postar=self.postar), CODIGO)
        falado = perguntas.responder("o que é isso", postar=self.postar)
        self.assertNotIn("`", falado)
        (site, limite), (voz, _) = self.corpos
        self.assertGreater(site["options"]["num_predict"], voz["options"]["num_predict"])
        self.assertGreaterEqual(limite, 120)
        self.assertIs(voz["think"], False)

    def test_pedidos_digitados_aceitos(self):
        for texto in ("escreva um código em python", "me dá um exemplo de api em Python",
                      "o que é uma api"):
            self.assertIs(comandos.preparar(texto), perguntas.responder_no_site, texto)
        self.assertIsNone(comandos.preparar("desligue o computador"))

    def test_modelo_de_codigo_so_para_codigo_no_site(self):
        perguntas.responder_no_site("escreva um código em python", postar=self.postar)
        perguntas.responder_no_site("o que é uma api", postar=self.postar)
        perguntas.responder("o que é python", postar=self.postar)
        self.assertEqual([c["model"] for c, _ in self.corpos], ["coder", "comum", "comum"])

    def test_continuacao_de_codigo_segue_no_modelo_de_codigo(self):
        with patch.object(perguntas, "lembrar", lambda: [("some", CODIGO)]):
            perguntas.responder_no_site("e se forem três", postar=self.postar)
        self.assertEqual(self.corpos[0][0]["model"], "coder")

    def test_sem_o_modelo_de_codigo_usa_o_comum(self):
        def postar(corpo, timeout):
            if corpo["model"] == "coder":
                raise urllib.error.HTTPError("u", 404, "nao existe", {}, None)
            return self.postar(corpo, timeout)

        with self.assertLogs("leonidas.perguntas", "WARNING"):
            resposta = perguntas.responder_no_site("um script bash", postar=postar)
        self.assertEqual(resposta, CODIGO)
