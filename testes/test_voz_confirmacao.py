import unittest
from types import SimpleNamespace
from unittest import mock

from leonidas import despacho
from leonidas.confirmacao import Gerente


def _intencao(skill, **argumentos):
    return SimpleNamespace(skill=skill, argumentos=argumentos)


def _obter(nome):
    return SimpleNamespace(destrutiva=(nome == "fechar"))


class TestConfirmacaoPorVoz(unittest.TestCase):
    def setUp(self):
        self.interpretar = self._patch(mock.patch.object(despacho, "interpretar"))
        self.executar = self._patch(
            mock.patch.object(despacho.registry, "executar", return_value="Fechando Zed.")
        )
        self._patch(mock.patch.object(despacho.registry, "obter", _obter))
        self._patch(mock.patch.object(despacho, "_gerente", Gerente()))
        self.interpretar.return_value = _intencao("fechar", alvo="zed")

    def _patch(self, patcher):
        objeto = patcher.start()
        self.addCleanup(patcher.stop)
        return objeto

    def test_por_texto_fecha_direto(self):
        self.assertEqual(despacho.processar("feche o zed"), "Fechando Zed.")
        self.executar.assert_called_once_with("fechar", {"alvo": "zed"})

    def test_por_voz_pergunta_e_nao_executa(self):
        resposta = despacho.processar("Feche o Zed.", por_voz=True)
        self.assertEqual(resposta, "Confirma: Feche o Zed? Diga sim ou não.")
        self.executar.assert_not_called()

    def test_por_voz_sim_executa(self):
        despacho.processar("Feche o Zed.", por_voz=True)
        self.assertEqual(despacho.processar("Sim.", por_voz=True), "Fechando Zed.")
        self.executar.assert_called_once_with("fechar", {"alvo": "zed"})

    def test_por_voz_nao_cancela(self):
        despacho.processar("Feche o Zed.", por_voz=True)
        self.assertEqual(despacho.processar("Não.", por_voz=True), "Cancelado.")
        self.executar.assert_not_called()

    def test_por_voz_nao_destrutiva_executa_direto(self):
        self.interpretar.return_value = _intencao("abrir_app", alvo="chrome")
        self.executar.return_value = "Abrindo Chrome."
        self.assertEqual(despacho.processar("Abra o Chrome.", por_voz=True), "Abrindo Chrome.")
        self.executar.assert_called_once_with("abrir_app", {"alvo": "chrome"})

    def test_comando_novo_descarta_a_pendencia(self):
        intencoes = {
            "Feche o Zed.": _intencao("fechar", alvo="zed"),
            "Abra o Chrome.": _intencao("abrir_app", alvo="chrome"),
        }
        self.interpretar.side_effect = lambda texto: intencoes[texto]
        despacho.processar("Feche o Zed.", por_voz=True)
        self.executar.return_value = "Abrindo Chrome."
        self.assertEqual(despacho.processar("Abra o Chrome.", por_voz=True), "Abrindo Chrome.")
        self.executar.assert_called_once_with("abrir_app", {"alvo": "chrome"})


if __name__ == "__main__":
    unittest.main()
