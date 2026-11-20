import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from leonidas import despacho, registry
from leonidas.configuracao import frases, por_voz, recarregar
from leonidas.router import interpretar
from leonidas.skills import configurar
from leonidas.texto import normalizar


class TestRoteamento(unittest.TestCase):
    def _skill(self, texto):
        intencao = interpretar(texto)
        return (intencao.skill, intencao.argumentos) if intencao else None

    def test_ajuste_em_varias_formas(self):
        for frase, pedido in [
            ("Fala mais devagar.", "mais devagar"),
            ("fale mais devagar", "mais devagar"),
            ("mais devagar", "mais devagar"),
            ("Fala mais rápido", "mais rapido"),
            ("vai mais rápido", "mais rapido"),
        ]:
            with self.subTest(frase=frase):
                self.assertEqual(self._skill(frase), ("configurar", {"pedido": pedido}))

    def test_consulta_aceita_da_e_de(self):
        for frase in ["Qual a velocidade de fala?", "qual é a velocidade da fala",
                      "velocidade da fala", "me diz a velocidade da fala"]:
            with self.subTest(frase=frase):
                skill, _ = self._skill(frase)
                self.assertEqual(skill, "consultar_config")

    def test_vem_antes_do_eco(self):
        self.assertEqual(self._skill("fale mais devagar")[0], "configurar")
        self.assertEqual(self._skill("fale bom dia")[0], "eco")

    def test_seguranca_e_manuais_ficam_fora(self):
        self.assertNotIn("limiar", frases.padrao_ajuste())
        for frase in ["qual o limiar minimo", "qual o limiar da wake word"]:
            with self.subTest(frase=frase):
                achado = self._skill(frase)
                self.assertTrue(achado is None or achado[0] not in {"configurar", "consultar_config"})

    def test_rotulos_nao_se_repetem(self):
        rotulos = [normalizar(r) for o in por_voz() for r in o.rotulos_voz]
        self.assertEqual(len(rotulos), len(set(rotulos)))

    def test_skills_tem_descricao_e_exemplo(self):
        for nome in ("configurar", "consultar_config"):
            alvo = registry.obter(nome)
            self.assertTrue(alvo.descricao.strip())
            self.assertTrue(alvo.exemplo.strip())

    def test_definir_e_restaurar(self):
        self.assertEqual(self._skill("Velocidade de fala em 1 08."),
                         ("definir_config", {"alvo": "velocidade de fala", "numero": "1 08"}))
        self.assertEqual(self._skill("põe a velocidade da fala em 1,1")[0], "definir_config")
        for frase in ["volta a velocidade da fala ao padrão", "velocidade da fala padrão",
                      "deixa a velocidade da fala normal"]:
            with self.subTest(frase=frase):
                self.assertEqual(self._skill(frase)[0], "restaurar_config")

    def test_skills_novas_tem_descricao_e_exemplo_que_caem_nelas(self):
        for nome in ("definir_config", "restaurar_config"):
            alvo = registry.obter(nome)
            self.assertTrue(alvo.descricao.strip())
            self.assertEqual(self._skill(alvo.exemplo)[0], nome)


class TestSkills(unittest.TestCase):
    def test_pedidos_viram_sentido(self):
        with patch.object(configurar.ajuste, "ajustar", return_value="ok") as ajustar:
            configurar.configurar("mais devagar")
            ajustar.assert_called_with("fala.velocidade", 1)
            configurar.configurar("mais rapido")
            ajustar.assert_called_with("fala.velocidade", -1)

    def test_pedido_desconhecido(self):
        self.assertEqual(configurar.configurar("sei la"), "Não sei ajustar isso.")

    def test_consulta_chama_a_opcao_certa(self):
        with patch.object(configurar.ajuste, "consultar", return_value="ok") as consultar:
            configurar.consultar_config("velocidade de fala")
            consultar.assert_called_with("fala.velocidade")

    def test_definir_junta_as_casas_do_numero(self):
        with patch.object(configurar.ajuste, "definir", return_value="ok") as definir:
            configurar.definir_config("velocidade de fala", "1 08")
            definir.assert_called_with("fala.velocidade", 1.08)


class TestFimAFim(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.addCleanup(recarregar)  # roda por último, já com o ambiente restaurado
        self.enterContext(patch.dict(os.environ, {"XDG_CONFIG_HOME": pasta.name}))
        os.environ.pop("LEONIDAS_FALA_VELOCIDADE", None)
        self.arquivo = Path(pasta.name) / "leonidas" / "fala.toml"
        recarregar()

    def test_ajusta_consulta_e_persiste(self):
        resposta = despacho.processar("fala mais devagar", por_voz=True)
        self.assertEqual(resposta, "Ok, mais devagar. Velocidade da fala de 1,08 para 1,13.")
        self.assertEqual(despacho.processar("qual a velocidade de fala", por_voz=True),
                         "Velocidade da fala em 1,13.")
        despacho.processar("fale mais rápido", por_voz=True)
        with self.arquivo.open("rb") as arquivo:
            self.assertEqual(tomllib.load(arquivo)["fala"]["velocidade"], 1.08)

    def test_definir_valor_exato_e_voltar_ao_padrao(self):
        resposta = despacho.processar("velocidade da fala em 1,1", por_voz=True)
        self.assertEqual(resposta, "Ok. Velocidade da fala de 1,08 para 1,1.")
        resposta = despacho.processar("volta a velocidade da fala ao padrão", por_voz=True)
        self.assertEqual(resposta, "Ok. Velocidade da fala voltou ao padrão, 1,08.")
        self.assertFalse(self.arquivo.exists())