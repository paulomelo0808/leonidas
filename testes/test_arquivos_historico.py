import unittest

from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.historico import MAXIMO, TEMPO, Entrada, Historico


class Relogio:
    def __init__(self):
        self.agora = 0.0

    def __call__(self):
        return self.agora


def entrada(nome, feitos=None, erro=None):
    def desfazer():
        if feitos is not None:
            feitos.append(nome)
        if erro:
            raise erro

    return Entrada(f"Desfazer {nome}?", f"Desfeito {nome}.", desfazer)


class TestHistorico(unittest.TestCase):
    def test_vazio(self):
        self.assertIsNone(Historico().ultima())

    def test_ultima_e_retirar(self):
        h, a, b = Historico(), entrada("a"), entrada("b")
        h.registrar(a)
        h.registrar(b)
        self.assertIs(h.ultima(), b)
        h.retirar(b)
        self.assertIs(h.ultima(), a)

    def test_expira(self):
        relogio = Relogio()
        h = Historico(relogio)
        h.registrar(entrada("a"))
        relogio.agora = TEMPO
        self.assertIsNotNone(h.ultima())
        relogio.agora = TEMPO + 1
        self.assertIsNone(h.ultima())

    def test_guarda_so_as_ultimas(self):
        h = Historico()
        for i in range(MAXIMO + 2):
            h.registrar(entrada(str(i)))
        self.assertEqual(len(h._itens), MAXIMO)

    def test_pausado_nao_registra(self):
        h = Historico()
        with h.pausado():
            h.registrar(entrada("a"))
        self.assertIsNone(h.ultima())


class TestGrupo(unittest.TestCase):
    def test_vira_uma_entrada_que_desfaz_na_ordem_inversa(self):
        h, feitos = Historico(), []
        with h.agrupar() as grupo:
            for nome in "abc":
                h.registrar(entrada(nome, feitos))
            grupo.descrever("Desfazer tudo?", "Tudo desfeito.")
        self.assertEqual(len(h._itens), 1)
        ultima = h.ultima()
        self.assertEqual((ultima.pergunta, ultima.sucesso), ("Desfazer tudo?", "Tudo desfeito."))
        ultima.desfazer()
        self.assertEqual(feitos, ["c", "b", "a"])

    def test_uma_so_sem_descricao_fica_como_estava(self):
        h, a = Historico(), entrada("a")
        with h.agrupar():
            h.registrar(a)
        self.assertIs(h.ultima(), a)

    def test_grupo_vazio_nao_registra(self):
        h = Historico()
        with h.agrupar():
            pass
        self.assertIsNone(h.ultima())

    def test_varias_sem_descricao_tem_texto_generico(self):
        h = Historico()
        with h.agrupar():
            h.registrar(entrada("a"))
            h.registrar(entrada("b"))
        self.assertEqual(h.ultima().pergunta, "Desfazer as 2 últimas ações?")

    def test_falha_parcial_tenta_todas_e_avisa(self):
        h, feitos = Historico(), []
        with h.agrupar() as grupo:
            h.registrar(entrada("a", feitos))
            h.registrar(entrada("b", feitos, erro=ErroAcao("x")))
            h.registrar(entrada("c", feitos))
            grupo.descrever("?", "ok")
        with self.assertRaises(ErroAcao) as ctx:
            h.ultima().desfazer()
        self.assertEqual(feitos, ["c", "b", "a"])
        self.assertIn("Desfiz 2 de 3", str(ctx.exception))