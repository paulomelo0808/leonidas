import json
import unittest
from unittest import mock

from leonidas import registry, router
import leonidas.skills  # noqa: F401
from leonidas.integracoes import ntfy


class TestCliente(unittest.TestCase):
    def test_corpo_json_com_acentos(self):
        corpo = json.loads(ntfy.montar_corpo("leo-x", "Terminei a tarefa", "Leonidas", 4))
        self.assertEqual(
            corpo, {"topic": "leo-x", "message": "Terminei a tarefa", "title": "Leonidas", "priority": 4}
        )

    def test_envia_para_o_servidor_com_timeout(self):
        visto = {}
        ntfy.enviar("oi", "leo-x", servidor="https://ntfy.sh/", timeout=3.0,
                    postar=lambda url, corpo, timeout: visto.update(url=url, timeout=timeout))
        self.assertEqual(visto, {"url": "https://ntfy.sh", "timeout": 3.0})

    def test_falha_de_rede_vira_erro_ntfy(self):
        def postar(url, corpo, timeout):
            raise TimeoutError("sem rede")

        with self.assertRaises(ntfy.ErroNtfy):
            ntfy.enviar("oi", "leo-x", postar=postar)

    def test_topico_ou_mensagem_vazios(self):
        for topico, mensagem in (("", "oi"), ("leo-x", "  ")):
            with self.assertRaises(ntfy.ErroNtfy):
                ntfy.enviar(mensagem, topico, postar=lambda *a: None)


class TestSkill(unittest.TestCase):
    def test_sem_topico(self):
        with mock.patch("leonidas.skills.avisos.segredos.obter", return_value=None):
            self.assertEqual(registry.executar("aviso_teste", {}), "Falta configurar o tópico do ntfy.")

    def test_envia(self):
        with mock.patch("leonidas.skills.avisos.segredos.obter", side_effect=["leo-x", None]), \
             mock.patch("leonidas.skills.avisos.ntfy.enviar") as enviar:
            self.assertEqual(registry.executar("aviso_teste", {}), "Aviso enviado para o celular.")
        self.assertEqual(enviar.call_args.args[1], "leo-x")

    def test_falha_responde_sem_quebrar(self):
        with mock.patch("leonidas.skills.avisos.segredos.obter", side_effect=["leo-x", None]), \
             mock.patch("leonidas.skills.avisos.ntfy.enviar", side_effect=ntfy.ErroNtfy("x")):
            self.assertEqual(registry.executar("aviso_teste", {}), "Não consegui enviar o aviso.")


class TestRegra(unittest.TestCase):
    def test_frases(self):
        for frase in ("Mande um aviso de teste para o celular", "manda uma notificação pro celular"):
            intencao = router.interpretar(frase)
            self.assertIsNotNone(intencao, frase)
            self.assertEqual(intencao.skill, "aviso_teste")


if __name__ == "__main__":
    unittest.main()