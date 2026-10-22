import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas.apps.indice import App
from leonidas.despacho import processar
from leonidas.janelas.listagem import Janela
from leonidas.router import Intencao, interpretar

PREFIXO = "leonidas.skills.janelas."


def _app(id_: str, nome: str, termos: tuple[str, ...]) -> App:
    return App(id_, nome, Path("/x.desktop"), termos)


ZED = _app("dev.zed.Zed", "Zed", ("zed",))
BRUNO = _app("Bruno", "Bruno", ("bruno",))
J_ZED_1 = Janela("0x02600001", 0, "dev.zed.Zed.dev.zed.Zed", "")
J_ZED_2 = Janela("0x0260001a", 0, "dev.zed.Zed.dev.zed.Zed", "")
J_CHROME = Janela("0x03600004", -1, "google-chrome.Google-chrome", "")
JANELAS = [J_ZED_1, J_CHROME, J_ZED_2]


class TestSkillJanela(unittest.TestCase):
    def setUp(self):
        padroes = (
            patch(PREFIXO + "obter_indice", return_value=[ZED, BRUNO]),
            patch(PREFIXO + "listar_janelas", return_value=JANELAS),
            patch(PREFIXO + "id_ativo", return_value="0x03600004"),
            patch(PREFIXO + "executar", return_value=True),
        )
        _, _, self.ativo, self.executar = (p.start() for p in padroes)
        for p in padroes:
            self.addCleanup(p.stop)

    def test_maximiza_todas_as_janelas_do_app(self):
        self.assertEqual(processar("Maximiza o Zed"), "Maximizando Zed.")
        self.executar.assert_called_once_with("maximizar", (J_ZED_1, J_ZED_2))

    def test_janela_ativa_sem_alvo(self):
        self.assertEqual(processar("minimiza"), "Minimizando a janela ativa.")
        self.executar.assert_called_once_with("minimizar", (J_CHROME,))

    def test_janela_ativa_por_palavra(self):
        self.assertEqual(processar("restaura a janela"), "Restaurando a janela ativa.")
        self.executar.assert_called_once_with("restaurar", (J_CHROME,))

    def test_sem_janela_ativa(self):
        self.ativo.return_value = None
        self.assertEqual(processar("maximiza"), "Não consegui identificar a janela ativa.")
        self.executar.assert_not_called()

    def test_app_conhecido_mas_fechado(self):
        self.assertEqual(processar("maximiza o bruno"), "Não há janelas de Bruno abertas.")
        self.executar.assert_not_called()

    def test_app_desconhecido(self):
        self.assertEqual(
            processar("maximiza o foobar"),
            "Não conheço um programa chamado foobar.",
        )

    def test_falha_na_execucao(self):
        self.executar.return_value = False
        self.assertEqual(processar("maximiza o zed"), "Não consegui maximizar Zed.")


class TestRegraJanela(unittest.TestCase):
    def test_reconhece_acao_e_alvo(self):
        self.assertEqual(
            interpretar("Maximiza o Zed!"),
            Intencao("janela", {"acao": "maximiza", "alvo": "zed"}),
        )

    def test_reconhece_acao_sem_alvo(self):
        self.assertEqual(
            interpretar("minimiza"),
            Intencao("janela", {"acao": "minimiza", "alvo": None}),
        )


if __name__ == "__main__":
    unittest.main()