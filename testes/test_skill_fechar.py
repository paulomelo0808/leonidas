import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas.apps.indice import App
from leonidas.confirmacao import Gerente
from leonidas.despacho import processar
from leonidas.janelas.listagem import Janela
from leonidas.router import Intencao, interpretar

PREFIXO = "leonidas.skills.fechar."


def _app(id_: str, nome: str, termos: tuple[str, ...]) -> App:
    return App(id_, nome, Path("/x.desktop"), termos)


ZED = _app("dev.zed.Zed", "Zed", ("zed",))
BRUNO = _app("Bruno", "Bruno", ("bruno",))
CALCULADORA = _app("calc", "Calculadora", ("calculadora",))
J_ZED_1 = Janela("0x02600001", 0, "dev.zed.Zed.dev.zed.Zed", "")
J_ZED_2 = Janela("0x0260001a", 0, "dev.zed.Zed.dev.zed.Zed", "")
J_BRUNO = Janela("0x07000001", 0, "Bruno.Bruno", "")
JANELAS = [J_ZED_1, J_BRUNO, J_ZED_2]


class TestSkillFechar(unittest.TestCase):
    def setUp(self):
        padroes = (
            patch(PREFIXO + "obter_indice", return_value=[ZED, BRUNO, CALCULADORA]),
            patch(PREFIXO + "listar_janelas", return_value=JANELAS),
            patch(PREFIXO + "executar", return_value=True),
            patch("leonidas.despacho._gerente", Gerente()),
            patch(PREFIXO + "id_ativo", return_value=None),)
        _, self.listar, self.executar, _, _ = (p.start() for p in padroes)
        for p in padroes:
            self.addCleanup(p.stop)


    def test_uma_janela_fecha_direto(self):
        self.assertEqual(processar("fecha o bruno"), "Fechando Bruno.")
        self.executar.assert_called_once_with("fechar", (J_BRUNO,))

    def test_varias_janelas_pedem_confirmacao(self):
        self.assertEqual(
            processar("fecha o zed"), "Fechar 2 janelas de Zed? Diga sim ou não."
        )
        self.executar.assert_not_called()

    def test_sim_fecha_todas(self):
        processar("fecha o zed")
        self.assertEqual(processar("sim"), "Fechando Zed.")
        self.executar.assert_called_once_with("fechar", (J_ZED_1, J_ZED_2))

    def test_nao_cancela(self):
        processar("fecha o zed")
        self.assertEqual(processar("não"), "Cancelado.")
        self.executar.assert_not_called()

    def test_janelas_fechadas_antes_do_sim(self):
        processar("fecha o zed")
        self.listar.return_value = []
        self.assertEqual(processar("sim"), "Zed já foi fechado.")
        self.executar.assert_not_called()

    def test_app_conhecido_mas_fechado(self):
        self.assertEqual(processar("fecha a calculadora"), "Não há janelas de Calculadora abertas.")

    def test_app_desconhecido(self):
        self.assertEqual(
            processar("fecha o foobar"), "Não conheço um programa chamado foobar."
        )

    def test_recusa_grafia_aproximada(self):
        self.assertEqual(
            processar("fecha o zede"), "Não conheço um programa chamado zede."
        )
        self.executar.assert_not_called()

    def test_falha_ao_fechar(self):
        self.executar.return_value = False
        self.assertEqual(processar("fecha o bruno"), "Não consegui fechar Bruno.")

    def test_regra_de_voz(self):
        self.assertEqual(
            interpretar("Fecha o Zed!"), Intencao("fechar", {"alvo": "zed"})
        )


if __name__ == "__main__":
    unittest.main()