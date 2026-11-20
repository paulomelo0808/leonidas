import time
import unittest
from unittest.mock import patch

from leonidas import historico, registry
from leonidas.router import interpretar
from leonidas.skills import consultas_historico as consultas

AGORA = time.mktime((2026, 11, 20, 15, 0, 0, 0, 0, -1))
HOJE = AGORA - 3600  # 14h de hoje


def linha(ouvido, skill, momento=HOJE, sucesso=True):
    return {"ouvido": ouvido, "skill": skill, "momento": momento, "sucesso": int(sucesso)}


class Falso:
    def __init__(self, erros=(), total=0, falhas=0, pedidos=(), ligado=True):
        self._erros, self._resumo, self._pedidos, self._ligado = erros, (total, falhas), pedidos, ligado

    def ligado(self):
        return self._ligado

    def ultimos_erros(self, limite=3):
        return list(self._erros)[:limite]

    def resumo_do_dia(self, inicio):
        self.inicio = inicio
        return self._resumo

    def pedidos_do_dia(self, inicio, limite=3):
        return list(self._pedidos)[:limite]


class TestRoteamento(unittest.TestCase):
    def _skill(self, texto):
        intencao = interpretar(texto)
        return intencao.skill if intencao else None

    def test_erros(self):
        for frase in ["Últimos erros.", "Próximos erros.", "quais foram os últimos erros", "me diz os últimos erros",
                      "fale os últimos erros", "o que deu errado", "quais comandos falharam hoje"]:
            with self.subTest(frase=frase):
                self.assertEqual(self._skill(frase), "ultimos_erros")

    def test_pedidos_de_hoje(self):
        for frase in ["O que pedi hoje?", "o que eu pedi hoje", "quais comandos eu fiz hoje",
                      "o que eu já falei hoje", "O que pedir hoje?"]:
            with self.subTest(frase=frase):
                self.assertEqual(self._skill(frase), "pedidos_de_hoje")

    def test_eco_continua_funcionando(self):
        self.assertEqual(self._skill("fale bom dia"), "eco")

    def test_skills_tem_descricao_e_exemplo_que_caem_nelas(self):
        for nome in ("ultimos_erros", "pedidos_de_hoje"):
            alvo = registry.obter(nome)
            self.assertTrue(alvo.descricao.strip())
            self.assertEqual(self._skill(alvo.exemplo), nome)


class TestRespostas(unittest.TestCase):
    def test_sem_erros(self):
        self.assertEqual(consultas.resposta_erros(Falso(), AGORA), "Nenhum erro registrado.")

    def test_um_erro_e_varios(self):
        um = Falso(erros=[linha("abra e apace downloads.", "abrir_app", AGORA - 300, False)])
        self.assertEqual(consultas.resposta_erros(um, AGORA),
                         "O último erro foi: abra e apace downloads, há 5 minutos.")
        varios = Falso(erros=[linha("xyz abc", None, AGORA - 30, False),
                              linha("abre o foo", "abrir_app", AGORA - 7300, False)])
        self.assertEqual(consultas.resposta_erros(varios, AGORA),
                         "Os últimos erros foram: xyz abc, agora há pouco; abre o foo, há 2 horas.")

    def test_o_que_foi_ditado_nao_e_lido(self):
        falso = Falso(erros=[linha("anota que a senha é 1234", "anotar", AGORA - 60, False)])
        resposta = consultas.resposta_erros(falso, AGORA)
        self.assertIn("uma anotação", resposta)
        self.assertNotIn("1234", resposta)

    def test_hoje_sem_pedidos(self):
        self.assertEqual(consultas.resposta_hoje(Falso(), AGORA), "Hoje você ainda não pediu nada.")

    def test_hoje_com_pedidos_e_falhas(self):
        falso = Falso(total=12, falhas=2, pedidos=[linha("Abre a pasta Documentos.", "abrir_pasta"),
                                                   linha("Fecha o Chrome.", "fechar")])
        self.assertEqual(consultas.resposta_hoje(falso, AGORA),
                         "Hoje você fez 12 pedidos, 2 não funcionaram. "
                         "Os últimos foram: Abre a pasta Documentos; Fecha o Chrome.")

    def test_hoje_singular(self):
        falso = Falso(total=1, falhas=1, pedidos=[linha("oi", "eco")])
        self.assertEqual(consultas.resposta_hoje(falso, AGORA),
                         "Hoje você fez 1 pedido, um não funcionou. O último foi: uma repetição.")

    def test_hoje_comeca_na_meia_noite_local(self):
        falso = Falso(total=1)
        consultas.resposta_hoje(falso, AGORA)
        self.assertEqual(falso.inicio, time.mktime((2026, 11, 20, 0, 0, 0, 0, 0, -1)))


class TestSkills(unittest.TestCase):
    def test_sem_historico_instalado(self):
        historico.usar(None)
        self.assertEqual(consultas.ultimos_erros(), consultas.DESLIGADO)
        self.assertEqual(consultas.pedidos_de_hoje(), consultas.DESLIGADO)

    def test_historico_desligado_pela_retencao(self):
        self.addCleanup(historico.usar, None)
        historico.usar(Falso(ligado=False))
        self.assertEqual(consultas.ultimos_erros(), consultas.DESLIGADO)

    def test_skill_usa_o_historico_instalado(self):
        self.addCleanup(historico.usar, None)
        historico.usar(Falso(erros=[linha("abre o foo", "abrir_app", time.time() - 120, False)]))
        self.assertEqual(consultas.ultimos_erros(), "O último erro foi: abre o foo, há 2 minutos.")
        