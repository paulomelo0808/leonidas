import unittest
from unittest.mock import patch

from leonidas import perguntas
from leonidas.interface import comandos

CODIGO = "Assim:\n```python\ndef ola_mundo():\n    return 1\n```"


class TestSite(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(perguntas, "guardar", None))
        self.enterContext(patch.object(perguntas, "lembrar", None))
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
