import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas.voz import dica


class DicaCerebroTeste(unittest.TestCase):
    def test_verbos_incluem_os_comandos_do_cerebro(self):
        for palavra in ("anota", "decidi", "decisões", "arquitetura", "estado atual", "próximo passo"):
            with self.subTest(palavra=palavra):
                self.assertIn(palavra, dica.VERBOS)

    def test_fixas_personalizadas(self):
        self.assertEqual(dica.montar_dica(["Chrome"], fixas="Leonidas, BIOVOX"), "Leonidas, BIOVOX: Chrome.")

    def test_dica_dos_apps_traz_os_projetos_do_vault(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "10-Projetos"
            for nome in ("Leonidas", "BIOVOX", "Reabilita360"):
                (raiz / nome).mkdir(parents=True)
            (raiz / "Leonidas" / "Leonidas.md").write_text(
                "---\naliases: [leo, l.e.o]\n---\n", encoding="utf-8"
            )
            with mock.patch.dict(os.environ, {"LEONIDAS_VAULT": tmp}), \
                    mock.patch.object(dica, "obter_indice", return_value=[]):
                texto = dica.dica_dos_apps()
        self.assertIn("BIOVOX, leo, Reabilita360", texto)
        self.assertNotIn("l.e.o", texto)
        self.assertEqual(texto.count("Leonidas"), 1)

    def test_sem_vault_a_dica_continua_funcionando(self):
        with mock.patch.dict(os.environ, {"LEONIDAS_VAULT": "/nao/existe"}), \
                mock.patch.object(dica, "obter_indice", return_value=[]):
            self.assertEqual(dica.dica_dos_apps(), f"{dica.VERBOS}.")


if __name__ == "__main__":
    unittest.main()