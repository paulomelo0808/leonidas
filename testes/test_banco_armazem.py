import tempfile
import unittest
from pathlib import Path

from leonidas.banco import abrir, armazem as armazens
from leonidas.banco.armazem import Armazem

LOG = "leonidas.banco.armazem"


class TestArmazem(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.con = abrir(Path(temporaria.name) / "leonidas.db")
        self.addCleanup(self.con.close)
        self.agora = 1000.0
        self.armazem = Armazem(abrir=lambda: self.con, relogio=lambda: self.agora)

    def test_json_ida_e_volta(self):
        self.armazem.gravar("k", {"pastas": ["/a/Vídeos"], "n": 2}, 60)
        self.assertEqual(self.armazem.ler("k"), {"pastas": ["/a/Vídeos"], "n": 2})

    def test_vence_com_a_validade(self):
        self.armazem.gravar("k", [1], 60)
        self.agora += 59
        self.assertEqual(self.armazem.ler("k"), [1])
        self.agora += 1
        self.assertIsNone(self.armazem.ler("k"))

    def test_sem_validade_fica(self):
        self.armazem.gravar("k", [1])
        self.agora += 10**9
        self.assertEqual(self.armazem.ler("k"), [1])

    def test_apagar_e_limpar_vencidos(self):
        self.armazem.gravar("a", 1, 5)
        self.armazem.gravar("b", 2, 500)
        self.agora += 10
        self.assertEqual(self.armazem.limpar_vencidos(), 1)
        self.armazem.apagar("b")
        self.assertIsNone(self.armazem.ler("b"))

    def test_erros_nao_propagam(self):
        def quebrado():
            raise OSError("sem disco")

        sem_banco = Armazem(abrir=quebrado)
        with self.assertLogs(LOG, "ERROR"):
            self.assertIsNone(sem_banco.ler("k"))
            sem_banco.gravar("k", 1, 10)
            sem_banco.apagar("k")
            self.assertEqual(sem_banco.limpar_vencidos(), 0)

    def test_armazem_padrao_instalavel(self):
        self.addCleanup(armazens.usar, None)
        armazens.usar(self.armazem)
        self.assertIs(armazens.padrao(), self.armazem)

    def test_limpa_os_vencidos_sozinho_depois_de_um_dia(self):
        self.armazem.gravar("curta", 1, 10)  # primeira gravação: já limpa, não havia nada vencido
        self.agora += 3600
        self.armazem.gravar("outra", 2, 10)
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM contexto").fetchone()[0], 2)
        self.agora += 24 * 3600
        self.armazem.gravar("terceira", 3, 500)
        chaves = {r["chave"] for r in self.con.execute("SELECT chave FROM contexto")}
        self.assertEqual(chaves, {"terceira"})