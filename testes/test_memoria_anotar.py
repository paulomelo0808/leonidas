import tempfile
import unicodedata
import unittest
from datetime import datetime
from pathlib import Path

from leonidas.memoria import gravar, projetos
from leonidas.memoria.anotar import Anotacao, interpretar
from leonidas.memoria.projetos import Projeto

PROJETOS = [
    Projeto("Leonidas", ("leo", "l.e.o")),
    Projeto("Reabilita360"),
    Projeto("BIOVOX"),
]
AGORA = datetime(2026, 11, 11, 14, 32)


class InterpretarTeste(unittest.TestCase):
    def confere(self, frase, destino, projeto, texto, ultimo=None):
        esperado = Anotacao(destino, projeto, texto)
        self.assertEqual(interpretar(frase, PROJETOS, ultimo), esperado, frase)

    def test_decidi_com_projeto_no_fim(self):
        self.confere("Decidi usar JWT no Reabilita360", "Decisões", "Reabilita360", "Usar JWT")

    def test_destino_explicito_usa_o_ultimo_projeto(self):
        self.confere(
            "Coloca em decisões que irei usar tal coisa",
            "Decisões", "Leonidas", "Irei usar tal coisa", ultimo="Leonidas",
        )

    def test_proximo_passo_com_projeto(self):
        self.confere(
            "Próximo passo do Leonidas será configurar visão",
            "Próximos Passos", "Leonidas", "Configurar visão",
        )

    def test_proximo_passo_com_projeto_no_fim(self):
        self.confere(
            "O próximo passo é configurar visão no Leonidas",
            "Próximos Passos", "Leonidas", "Configurar visão",
        )

    def test_estado_atual_com_apelido(self):
        self.confere(
            "O estado atual do Leo é de atualizar o repositório.",
            "Estado Atual", "Leonidas", "Atualizar o repositório",
        )

    def test_apelido_com_pontos(self):
        self.confere(
            "O estado atual do L.E.O. é atualizar o repositório",
            "Estado Atual", "Leonidas", "Atualizar o repositório",
        )

    def test_nome_do_projeto_falado_com_espaco(self):
        self.confere(
            "Anota em arquitetura do Reabilita 360 que o app usa SQLite",
            "Arquitetura", "Reabilita360", "O app usa SQLite",
        )

    def test_poe_no_estado_atual(self):
        self.confere(
            "Põe no estado atual que o serviço sobe no login",
            "Estado Atual", "Leonidas", "O serviço sobe no login", ultimo="Leonidas",
        )

    def test_anota_que_decidi(self):
        self.confere(
            "Anota que decidi usar o Piper", "Decisões", "Leonidas", "Usar o Piper",
            ultimo="Leonidas",
        )

    def test_sem_destino_vai_ao_inbox(self):
        self.confere("Anota que preciso comprar um cabo", "Inbox", None, "Preciso comprar um cabo")

    def test_inbox_com_projeto_vira_etiqueta(self):
        self.confere(
            "Anota que preciso estudar visão no Leonidas",
            "Inbox", "Leonidas", "Preciso estudar visão no Leonidas",
        )

    def test_sem_projeto_nem_ultimo(self):
        self.confere("Decidi usar JWT", "Decisões", None, "Usar JWT")

    def test_acentos_decompostos(self):
        frase = unicodedata.normalize("NFD", "Próximo passo do Leonidas será configurar visão")
        self.confere(frase, "Próximos Passos", "Leonidas", "Configurar visão")

    def test_nao_e_anotacao(self):
        for frase in (
            "Como está o projeto Leonidas?",
            "Qual o estado atual do Leonidas?",
            "Abra o Chrome",
            "Coloca o volume em 50",
            "Anota",
        ):
            with self.subTest(frase=frase):
                self.assertIsNone(interpretar(frase, PROJETOS, "Leonidas"))


class VaultTeste(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)

    def escrever(self, rel, texto):
        caminho = self.raiz / rel
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(texto, encoding="utf-8")
        return caminho


class GravarTeste(VaultTeste):
    def ler(self, caminho):
        return caminho.read_text(encoding="utf-8")

    def test_decisao_acrescenta_linha_datada(self):
        nota = self.escrever("10-Projetos/Leonidas/Decisões.md", "# Decisões\n\n")
        gravar.gravar(Anotacao("Decisões", "Leonidas", "Usar JWT"), self.raiz, AGORA)
        self.assertEqual(self.ler(nota), "# Decisões\n\n- 11/11/2026: Usar JWT\n")

    def test_proximo_passo_vira_tarefa(self):
        nota = self.escrever("10-Projetos/Leonidas/Próximos Passos.md", "# Próximos Passos\n\n")
        gravar.gravar(Anotacao("Próximos Passos", "Leonidas", "Configurar visão"), self.raiz, AGORA)
        self.assertEqual(self.ler(nota), "# Próximos Passos\n\n- [ ] Configurar visão\n")

    def test_nao_apaga_o_que_ja_existe(self):
        nota = self.escrever("10-Projetos/Leonidas/Decisões.md", "# Decisões\n\n- antiga")
        gravar.gravar(Anotacao("Decisões", "Leonidas", "Usar JWT"), self.raiz, AGORA)
        self.assertEqual(self.ler(nota), "# Decisões\n\n- antiga\n- 11/11/2026: Usar JWT\n")

    def test_inbox_cria_a_nota_e_marca_o_projeto(self):
        caminho = gravar.gravar(
            Anotacao("Inbox", "Leonidas", "Preciso estudar visão"), self.raiz, AGORA
        )
        self.assertEqual(
            self.ler(caminho),
            "# Inbox\n\n- 11/11/2026 14:32: Preciso estudar visão #leonidas\n",
        )

    def test_inbox_sem_projeto_nao_tem_etiqueta(self):
        caminho = gravar.gravar(Anotacao("Inbox", None, "Comprar cabo"), self.raiz, AGORA)
        self.assertEqual(self.ler(caminho), "# Inbox\n\n- 11/11/2026 14:32: Comprar cabo\n")

    def test_projeto_inexistente_nao_cria_pasta(self):
        with self.assertRaises(OSError):
            gravar.gravar(Anotacao("Decisões", "Fantasma", "x"), self.raiz, AGORA)
        self.assertFalse((self.raiz / "10-Projetos" / "Fantasma").exists())

    def test_sem_projeto_e_erro(self):
        with self.assertRaises(ValueError):
            gravar.gravar(Anotacao("Decisões", None, "x"), self.raiz, AGORA)

    def test_nome_de_projeto_com_caminho_e_recusado(self):
        with self.assertRaises(ValueError):
            gravar.gravar(Anotacao("Decisões", "../fora", "x"), self.raiz, AGORA)


class ProjetosTeste(VaultTeste):
    def test_lista_com_apelidos_em_linha_e_em_lista(self):
        self.escrever(
            "10-Projetos/Leonidas/Leonidas.md",
            "---\ntipo: hub\naliases: [leo, l.e.o]\n---\n\n# Leonidas\n",
        )
        self.escrever(
            "10-Projetos/BIOVOX/BIOVOX.md",
            "---\ntipo: hub\naliases:\n  - bio\n  - 'bio vox'\n---\n\n# BIOVOX\n",
        )
        (self.raiz / "10-Projetos" / "Reabilita360").mkdir(parents=True)
        self.assertEqual(
            projetos.listar(self.raiz),
            [
                Projeto("BIOVOX", ("bio", "bio vox")),
                Projeto("Leonidas", ("leo", "l.e.o")),
                Projeto("Reabilita360", ()),
            ],
        )

    def test_vault_ausente(self):
        self.assertEqual(projetos.listar(self.raiz / "nao_existe"), [])


if __name__ == "__main__":
    unittest.main()
