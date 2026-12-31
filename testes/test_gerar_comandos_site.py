import unittest

from leonidas.memoria import gerar_comandos_site as gerador
from leonidas.registry import todas


class TestComandosDoSite(unittest.TestCase):
    def test_lista_do_site_esta_atualizada(self):
        self.assertEqual(
            gerador.ARQUIVO.read_text(encoding="utf-8"), gerador.conteudo(),
            "Rode: python -m leonidas.memoria.gerar_comandos_site")

    def test_nomes_dos_topicos_existem(self):
        existentes = {s.nome for s in todas()}
        for nomes in gerador.TOPICOS.values():
            self.assertLessEqual(nomes, existentes)


if __name__ == "__main__":
    unittest.main()
