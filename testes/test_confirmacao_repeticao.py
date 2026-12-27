import unittest
from unittest import mock

from leonidas import despacho
from leonidas.confirmacao import REPETIR, Confirmacao, Gerente


class _Relogio:
    def __init__(self):
        self.agora = 0.0

    def __call__(self):
        return self.agora


def _gerente():
    relogio = _Relogio()
    gerente = Gerente(validade=15.0, relogio=relogio)
    gerente.registrar(Confirmacao("Confirma?", lambda: "feito"))
    return gerente, relogio


class TestRepeticao(unittest.TestCase):
    def test_resposta_estranha_repete_a_pergunta_e_depois_aceita_sim(self):
        gerente, _ = _gerente()
        self.assertEqual(gerente.resolver("Seen.", lambda t: False), REPETIR)
        self.assertEqual(gerente.resolver("Sim!", lambda t: False), "feito")

    def test_duas_respostas_estranhas_cancelam(self):
        gerente, _ = _gerente()
        gerente.resolver("Seen.", lambda t: False)
        self.assertEqual(gerente.resolver("Hum.", lambda t: False), "Cancelado.")
        self.assertIsNone(gerente.resolver("sim", lambda t: False))

    def test_comando_conhecido_descarta_a_pendencia_e_segue_como_comando(self):
        gerente, _ = _gerente()
        self.assertIsNone(gerente.resolver("abra o zed", lambda t: True))
        self.assertIsNone(gerente.resolver("sim", lambda t: True))

    def test_repetir_renova_a_validade(self):
        gerente, relogio = _gerente()
        relogio.agora = 10.0
        gerente.resolver("Seen.", lambda t: False)
        relogio.agora = 20.0  # 10 s depois da repetição, ainda vale
        self.assertEqual(gerente.resolver("sim", lambda t: False), "feito")

    def test_pendencia_expirada_nao_repete(self):
        gerente, relogio = _gerente()
        relogio.agora = 16.0
        self.assertIsNone(gerente.resolver("Seen.", lambda t: False))

    def test_sem_predicado_mantem_o_comportamento_antigo(self):
        gerente, _ = _gerente()
        self.assertIsNone(gerente.resolver("qualquer coisa"))
        self.assertIsNone(gerente.resolver("sim"))


class TestDespachoPorVoz(unittest.TestCase):
    def test_resposta_estranha_repete_a_pergunta_e_o_sim_seguinte_confirma(self):
        gerente = Gerente()
        gerente.registrar(Confirmacao("Confirma?", lambda: "feito"))
        with mock.patch.object(despacho, "_gerente", gerente):
            self.assertEqual(despacho.processar("Seen.", por_voz=True), REPETIR)
            self.assertEqual(despacho.processar("Sim!", por_voz=True), "feito")

    def test_frase_sem_regra_nao_e_entendida(self):
        for frase in ("Fum", "o que é uma api rest"):
            self.assertEqual(despacho.processar(frase, por_voz=True), "Não entendi.")


if __name__ == "__main__":
    unittest.main()
