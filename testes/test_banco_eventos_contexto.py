import sqlite3
import tempfile
import unittest
from pathlib import Path

from leonidas.banco import abrir, contexto, eventos

DIA = 86400


class Base(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.con = abrir(Path(temporaria.name) / "leonidas.db")
        self.addCleanup(self.con.close)


class TestEventos(Base):
    def test_registra_e_lista_do_mais_novo_para_o_mais_antigo(self):
        eventos.registrar(self.con, "abre o chrome", "abrir_app", True, 120, agora=10.0)
        eventos.registrar(self.con, "xyz", None, False, 5, agora=20.0)
        recentes = eventos.recentes(self.con, 5)
        self.assertEqual([r["ouvido"] for r in recentes], ["xyz", "abre o chrome"])
        self.assertEqual(recentes[0]["sucesso"], 0)
        self.assertIsNone(recentes[0]["skill"])

    def test_limite_dos_recentes(self):
        for i in range(5):
            eventos.registrar(self.con, f"c{i}", "eco", True, 1, agora=float(i))
        self.assertEqual(len(eventos.recentes(self.con, 2)), 2)

    def test_poda_so_o_que_passou_da_retencao(self):
        agora = 100 * DIA
        eventos.registrar(self.con, "velho", "eco", True, 1, agora=agora - 31 * DIA)
        eventos.registrar(self.con, "novo", "eco", True, 1, agora=agora - 29 * DIA)
        self.assertEqual(eventos.podar(self.con, 30, agora), 1)
        self.assertEqual([r["ouvido"] for r in eventos.recentes(self.con)], ["novo"])

    def test_retencao_zero_apaga_tudo(self):
        eventos.registrar(self.con, "a", "eco", True, 1, agora=50.0)
        eventos.registrar(self.con, "b", "eco", True, 1, agora=60.0)
        self.assertEqual(eventos.podar(self.con, 0, agora=70.0), 2)
        self.assertEqual(eventos.recentes(self.con), [])

    def test_continua_recusando_dados_invalidos(self):
        with self.assertRaises(sqlite3.IntegrityError):
            eventos.registrar(self.con, "oi", "eco", True, -5)


class TestContexto(Base):
    def test_ler_dentro_e_fora_da_validade(self):
        contexto.gravar(self.con, "projeto", "leonidas", validade_s=60, agora=100.0)
        self.assertEqual(contexto.ler(self.con, "projeto", agora=159.0), "leonidas")
        self.assertIsNone(contexto.ler(self.con, "projeto", agora=160.0))

    def test_sem_validade_nao_expira(self):
        contexto.gravar(self.con, "k", "v", agora=1.0)
        self.assertEqual(contexto.ler(self.con, "k", agora=1e12), "v")

    def test_gravar_de_novo_renova_valor_e_validade(self):
        contexto.gravar(self.con, "k", "a", validade_s=10, agora=0.0)
        contexto.gravar(self.con, "k", "b", validade_s=10, agora=8.0)
        self.assertEqual(contexto.ler(self.con, "k", agora=15.0), "b")

    def test_chave_inexistente_e_apagar(self):
        self.assertIsNone(contexto.ler(self.con, "nada"))
        contexto.gravar(self.con, "k", "v")
        contexto.apagar(self.con, "k")
        self.assertIsNone(contexto.ler(self.con, "k"))

    def test_limpar_vencidos_so_leva_o_que_venceu(self):
        contexto.gravar(self.con, "vencida", "a", validade_s=5, agora=0.0)
        contexto.gravar(self.con, "viva", "b", validade_s=500, agora=0.0)
        contexto.gravar(self.con, "eterna", "c", agora=0.0)
        self.assertEqual(contexto.limpar_vencidos(self.con, agora=10.0), 1)
        self.assertEqual(contexto.ler(self.con, "viva", agora=10.0), "b")
        self.assertEqual(contexto.ler(self.con, "eterna", agora=10.0), "c")

    def test_json_ida_e_volta_com_acentos(self):
        contexto.gravar_json(self.con, "pastas", ["/home/a/Documentos", "/home/a/Vídeos"])
        self.assertEqual(contexto.ler_json(self.con, "pastas"),
                         ["/home/a/Documentos", "/home/a/Vídeos"])

    def test_json_quebrado_ou_ausente_devolve_o_padrao(self):
        contexto.gravar(self.con, "k", "{nao e json")
        with self.assertLogs("leonidas.banco.contexto", "WARNING"):
            self.assertEqual(contexto.ler_json(self.con, "k", padrao=[]), [])
        self.assertEqual(contexto.ler_json(self.con, "falta", padrao=[]), [])