import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas import configuracao, despacho, historico, persistencia
from leonidas.banco import abrir, armazem as armazens, eventos
from leonidas.configuracao.leitor import PASTA_PADROES


class TestAtivar(unittest.TestCase):
    def test_liga_historico_e_contexto_no_banco_da_casa(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        casa = Path(temporaria.name)
        self.enterContext(patch.object(Path, "home", return_value=casa))
        config = configuracao.carregar(PASTA_PADROES, casa / "sem_ajustes", {})
        self.enterContext(patch("leonidas.configuracao.atual", return_value=config))
        self.addCleanup(despacho.usar_historico, None)
        self.addCleanup(historico.usar, None)
        self.addCleanup(armazens.usar, None)

        from leonidas import perguntas
        self.addCleanup(setattr, perguntas, "guardar", None)
        self.addCleanup(setattr, perguntas, "lembrar", None)

        persistencia.ativar()

        self.assertEqual(despacho.processar("repita bom dia"), "bom dia")
        self.assertIsNotNone(armazens.padrao())
        con = abrir(casa / ".local/share/leonidas/leonidas.db")
        self.addCleanup(con.close)
        self.assertEqual(eventos.recentes(con)[0]["skill"], "eco")