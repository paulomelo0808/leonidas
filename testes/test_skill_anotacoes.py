import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas import despacho, router
from leonidas.confirmacao import Gerente
from leonidas.memoria.caderno import Caderno, Gravacao
from leonidas.skills import anotacoes


class RotaTeste(unittest.TestCase):
    def test_decidi_vai_para_anotar(self):
        frase = "Decidi usar JWT no Reabilita360"
        intencao = router.interpretar(frase)
        self.assertEqual(intencao.skill, "anotar")
        self.assertEqual(intencao.argumentos, {"original": frase})

    def test_frases_parecidas_nao_viram_anotacao(self):
        for frase in (
            "Coloca o volume em 50",
            "Qual o estado atual do Leonidas?",
            "Abra a pasta decisões",
            "Como está o projeto Leonidas?",
            "Estado atual do Leonidas",
        ):
            with self.subTest(frase=frase):
                intencao = router.interpretar(frase)
                self.assertTrue(intencao is None or intencao.skill != "anotar")

    def test_desfazer_tem_regra(self):
        for frase in (
            "Desfaz a última anotação",
            "Desfazer anotação",
            "Cancela a anotação",
            "Desfaza a anotação",
            "Desfaça a última anotação",
            "Desfaz a notação",
        ):
            with self.subTest(frase=frase):
                self.assertEqual(router.interpretar(frase).skill, "desfazer_anotacao")


class FluxoTeste(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        env = mock.patch.dict(os.environ, {"LEONIDAS_VAULT": tmp.name})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(setattr, anotacoes, "_caderno", anotacoes._caderno)
        anotacoes._caderno = Caderno()
        self.addCleanup(setattr, despacho, "_gerente", despacho._gerente)
        despacho._gerente = Gerente()
        self.nota(
            "10-Projetos/Leonidas/Leonidas.md",
            "---\ntipo: hub\naliases: [leo, l.e.o]\n---\n\n# Leonidas\n",
        )
        self.nota("10-Projetos/Leonidas/Decisões.md", "# Decisões\n\n")
        self.nota("10-Projetos/Leonidas/Próximos Passos.md", "# Próximos Passos\n\n")
        self.nota("10-Projetos/Reabilita360/Decisões.md", "# Decisões\n\n")

    def nota(self, rel, texto):
        caminho = self.raiz / rel
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(texto, encoding="utf-8")

    def ler(self, rel):
        return (self.raiz / rel).read_text(encoding="utf-8")

    def test_decisao_do_projeto_citado(self):
        resposta = despacho.processar("Decidi usar JWT no Reabilita360")
        self.assertEqual(resposta, "Anotei em Decisões do Reabilita360: Usar JWT.")
        conteudo = self.ler("10-Projetos/Reabilita360/Decisões.md")
        self.assertTrue(conteudo.startswith("# Decisões\n\n- "))
        self.assertTrue(conteudo.endswith(": Usar JWT\n"))

    def test_lembra_o_ultimo_projeto(self):
        despacho.processar("Próximo passo do Leo será configurar visão")
        resposta = despacho.processar("Coloca em decisões que vou usar Ollama")
        self.assertEqual(resposta, "Anotei em Decisões do Leonidas: Vou usar Ollama.")
        self.assertIn("- [ ] Configurar visão", self.ler("10-Projetos/Leonidas/Próximos Passos.md"))

    def test_sem_projeto_pergunta_e_nao_grava(self):
        resposta = despacho.processar("Decidi usar JWT")
        self.assertTrue(resposta.startswith("De qual projeto?"))
        self.assertIn("Reabilita360", resposta)
        self.assertEqual(self.ler("10-Projetos/Leonidas/Decisões.md"), "# Decisões\n\n")

    def test_responder_so_o_projeto_grava_a_frase_guardada(self):
        despacho.processar("Decidi usar JWT")
        resposta = despacho.processar("Reabilita360")
        self.assertEqual(resposta, "Anotei em Decisões do Reabilita360: Usar JWT.")
        conteudo = self.ler("10-Projetos/Reabilita360/Decisões.md")
        self.assertTrue(conteudo.endswith(": Usar JWT\n"))
        self.assertEqual(self.ler("10-Projetos/Leonidas/Decisões.md"), "# Decisões\n\n")

    def test_resposta_com_o_nome_falado_com_espaco(self):
        despacho.processar("Decidi usar JWT")
        resposta = despacho.processar("reabilita 360")
        self.assertEqual(resposta, "Anotei em Decisões do Reabilita360: Usar JWT.")

    def test_resposta_pelo_apelido_do_projeto(self):
        despacho.processar("Decidi usar Ollama")
        resposta = despacho.processar("Leo")
        self.assertEqual(resposta, "Anotei em Decisões do Leonidas: Usar Ollama.")

    def test_para_o_projeto_nao_cancela(self):
        despacho.processar("Decidi usar JWT")
        resposta = despacho.processar("Para o Reabilita360")
        self.assertEqual(resposta, "Anotei em Decisões do Reabilita360: Usar JWT.")

    def test_projeto_respondido_vira_o_atual(self):
        despacho.processar("Decidi usar JWT")
        despacho.processar("Reabilita360")
        resposta = despacho.processar("Decidi usar Redis")
        self.assertEqual(resposta, "Anotei em Decisões do Reabilita360: Usar Redis.")

    def test_resposta_que_nao_e_projeto_repete_e_depois_cancela(self):
        despacho.processar("Decidi usar JWT")
        primeira = despacho.processar("banana")
        self.assertTrue(primeira.startswith("Não entendi. De qual projeto?"))
        self.assertEqual(despacho.processar("banana"), "Cancelado.")
        self.assertEqual(self.ler("10-Projetos/Leonidas/Decisões.md"), "# Decisões\n\n")
        self.assertEqual(self.ler("10-Projetos/Reabilita360/Decisões.md"), "# Decisões\n\n")

    def test_cancela_a_pergunta_de_projeto(self):
        despacho.processar("Decidi usar JWT")
        self.assertEqual(despacho.processar("Cancela"), "Cancelado.")
        self.assertEqual(self.ler("10-Projetos/Leonidas/Decisões.md"), "# Decisões\n\n")
        self.assertEqual(self.ler("10-Projetos/Reabilita360/Decisões.md"), "# Decisões\n\n")

    def test_comando_novo_descarta_a_pergunta_de_projeto(self):
        despacho.processar("Decidi usar JWT")
        resposta = despacho.processar("Anota que preciso comprar um cabo")
        self.assertEqual(resposta, "Anotei no Inbox: Preciso comprar um cabo.")
        self.assertEqual(self.ler("10-Projetos/Reabilita360/Decisões.md"), "# Decisões\n\n")
        self.assertEqual(self.ler("10-Projetos/Leonidas/Decisões.md"), "# Decisões\n\n")

    def test_anota_sem_destino_vai_ao_inbox(self):
        resposta = despacho.processar("Anota que preciso comprar um cabo")
        self.assertEqual(resposta, "Anotei no Inbox: Preciso comprar um cabo.")
        self.assertIn("Preciso comprar um cabo", self.ler("00-Inbox/Inbox.md"))

    def test_desfaz_a_ultima_anotacao(self):
        despacho.processar("Decidi usar JWT no Reabilita360")
        self.assertEqual(despacho.processar("Desfaz a última anotação"), "Desfeito.")
        self.assertEqual(self.ler("10-Projetos/Reabilita360/Decisões.md"), "# Decisões\n\n")

    def test_desfazer_sem_anotacao(self):
        self.assertEqual(despacho.processar("Desfazer anotação"), "Não tenho anotação para desfazer.")

    def test_desfazer_recusa_se_a_nota_mudou(self):
        despacho.processar("Decidi usar JWT no Reabilita360")
        caminho = self.raiz / "10-Projetos/Reabilita360/Decisões.md"
        with caminho.open("a", encoding="utf-8") as arq:
            arq.write("- escrita à mão\n")
        resposta = despacho.processar("Desfaz a anotação")
        self.assertTrue(resposta.startswith("Não consegui desfazer"))
        self.assertIn("Usar JWT", caminho.read_text(encoding="utf-8"))


class CadernoTeste(unittest.TestCase):
    def caderno(self):
        agora = [0.0]
        caderno = Caderno(relogio=lambda: agora[0], validade=100)
        caderno.registrar("Leonidas", Gravacao(Path("x"), "linha"))
        return caderno, agora

    def test_projeto_vale_dentro_da_validade(self):
        caderno, agora = self.caderno()
        agora[0] = 99
        self.assertEqual(caderno.projeto_atual(), "Leonidas")

    def test_projeto_expira(self):
        caderno, agora = self.caderno()
        agora[0] = 101
        self.assertIsNone(caderno.projeto_atual())


if __name__ == "__main__":
    unittest.main()
