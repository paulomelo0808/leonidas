import tempfile
import unittest
from pathlib import Path

from leonidas.banco import abrir, conversas, perguntas


class TestConversas(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.arquivo = Path(temporaria.name) / "leonidas.db"
        self.con = abrir(self.arquivo)
        self.addCleanup(self.con.close)

    def guardar(self, pedido, resposta="Feito.", agora=100.0):
        return conversas.guardar(self.con, "voz", pedido, resposta, agora)

    def pedidos(self, **filtros):
        return [linha["pedido"] for linha in conversas.listar(self.con, **filtros)]

    def test_lista_da_mais_nova_para_a_mais_antiga(self):
        self.guardar("um")
        self.guardar("dois")
        self.assertEqual(self.pedidos(), ["dois", "um"])

    def test_busca_no_pedido_e_na_resposta_sem_acentos(self):
        self.guardar("Mostre a Memória.")
        self.guardar("e o disco?", "Há 77 gigas livres.")
        self.assertEqual(self.pedidos(termo="memoria"), ["Mostre a Memória."])
        self.assertEqual(self.pedidos(termo="GIGAS"), ["e o disco?"])

    def test_termo_so_com_pontuacao_nao_traz_tudo(self):
        self.guardar("um")
        self.assertEqual(self.pedidos(termo="%"), [])

    def test_paginacao(self):
        for nome in ("um", "dois", "três"):
            self.guardar(nome)
        primeira = conversas.listar(self.con, limite=2)
        self.assertEqual(self.pedidos(antes_de=primeira[-1]["id"]), ["um"])

    def test_apagar_uma(self):
        numero = self.guardar("um")
        self.assertTrue(conversas.apagar(self.con, numero))
        self.assertFalse(conversas.apagar(self.con, numero))

    def test_podar(self):
        self.guardar("velha", agora=0.0)
        self.guardar("nova", agora=40 * 86400)
        self.assertEqual(conversas.podar(self.con, 30, agora=40 * 86400), 1)
        self.assertEqual(self.pedidos(), ["nova"])
        self.assertEqual(conversas.podar(self.con, 0), 1)

    def test_apagar_historico_inclui_as_conversas(self):
        self.guardar("um")
        perguntas.apagar_historico(self.arquivo)
        self.assertEqual(self.pedidos(), [])

    def test_apagar_leva_o_comando_e_a_pergunta_do_mesmo_turno(self):
        numero = self.guardar("o que é api", "Uma interface.", agora=100.0)
        with self.con:
            for momento in (99.0, 500.0):
                self.con.execute("INSERT INTO eventos (momento, ouvido, sucesso) "
                                 "VALUES (?, 'o que é api', 1)", (momento,))
                self.con.execute("INSERT INTO perguntas (momento, pergunta, resposta) "
                                 "VALUES (?, 'o que é api', 'Uma interface.')", (momento,))
        conversas.apagar(self.con, numero)
        for tabela in ("eventos", "perguntas"):
            momentos = [r[0] for r in self.con.execute(f"SELECT momento FROM {tabela}")]
            self.assertEqual(momentos, [500.0], tabela)
