
import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas.apps.indice import App
from leonidas.confirmacao import Gerente
from leonidas.despacho import processar
from leonidas.janelas.listagem import Janela

PREFIXO = "leonidas.skills.fechar."

ZED = App("dev.zed.Zed", "Zed", Path("/zed.desktop"), ("zed",))
CHROME = App(
    "google-chrome",
    "Google Chrome",
    Path("/chrome.desktop"),
    ("google chrome", "chrome"),
)
BRUNO = App("Bruno", "Bruno", Path("/bruno.desktop"), ("bruno",))

J_ZED = Janela(
    "0x04000001", 0, "dev.zed.Zed.dev.zed.Zed",
    "Reabilita360, leonidas — assistente.py",
)
J_CLAUDE = Janela(
    "0x02600004", 0, "google-chrome.Google-chrome",
    "Lista - Claude - Google Chrome",
)
J_YOUTUBE = Janela(
    "0x02600010", 0, "google-chrome.Google-chrome",
    "Fulano canta - YouTube - Google Chrome",
)
J_BRUNO = Janela("0x07000001", 0, "Bruno.Bruno", "Bruno")


class TestFecharComJanelaEmDestaque(unittest.TestCase):
    def setUp(self):
        padroes = (
            patch(
                PREFIXO + "obter_indice",
                return_value=[ZED, CHROME, BRUNO],
            ),
            patch(
                PREFIXO + "listar_janelas",
                return_value=[J_ZED, J_CLAUDE, J_YOUTUBE, J_BRUNO],
            ),
            patch(PREFIXO + "executar", return_value=True),
            patch(PREFIXO + "id_ativo", return_value=None),
            patch("leonidas.despacho._gerente", Gerente()),
        )
        _, self.listar, self.executar, self.ativo, _ = (
            p.start() for p in padroes
        )
        for p in padroes:
            self.addCleanup(p.stop)

    def test_por_voz_uma_pergunta_so_com_o_projeto(self):
        self.assertEqual(
            processar("fecha o zed", por_voz=True),
            "Fechar Zed com Reabilita360, leonidas? Diga sim ou não.",
        )
        self.executar.assert_not_called()
        self.assertEqual(processar("sim", por_voz=True), "Fechando Zed.")
        self.executar.assert_called_once_with("fechar", (J_ZED,))

    def test_com_varias_janelas_fecha_so_a_em_destaque(self):
        self.ativo.return_value = J_YOUTUBE.id
        self.assertEqual(
            processar("fecha o chrome", por_voz=True),
            "Fechar Google Chrome com YouTube? Diga sim ou não.",
        )
        self.assertEqual(processar("sim", por_voz=True), "Fechando Google Chrome.")
        self.executar.assert_called_once_with("fechar", (J_YOUTUBE,))

    def test_sem_janela_em_destaque_pergunta_pela_quantidade(self):
        self.assertEqual(
            processar("fecha o chrome", por_voz=True),
            "Fechar 2 janelas de Google Chrome? Diga sim ou não.",
        )
        processar("sim", por_voz=True)
        self.executar.assert_called_once_with(
            "fechar", (J_CLAUDE, J_YOUTUBE)
        )

    def test_app_sem_titulo_conhecido_pergunta_so_pelo_nome(self):
        self.assertEqual(
            processar("fecha o bruno", por_voz=True),
            "Fechar Bruno? Diga sim ou não.",
        )

    def test_app_fechado_responde_sem_perguntar(self):
        self.listar.return_value = [J_CLAUDE]
        self.assertEqual(
            processar("fecha o zed", por_voz=True),
            "Não há janelas de Zed abertas.",
        )
        self.executar.assert_not_called()

    def test_nao_cancela(self):
        processar("fecha o zed", por_voz=True)
        self.assertEqual(processar("não", por_voz=True), "Cancelado.")
        self.executar.assert_not_called()

    def test_por_texto_com_varias_janelas_tambem_nomeia_a_da_frente(self):
        self.ativo.return_value = J_CLAUDE.id
        self.assertEqual(
            processar("fecha o chrome"),
            "Fechar Google Chrome com Claude? Diga sim ou não.",
        )


if __name__ == "__main__":
    unittest.main()
