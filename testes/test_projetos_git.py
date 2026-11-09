import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from leonidas.projetos import git_status as gs

TEM_GIT = shutil.which("git") is not None


def _git(pasta: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(pasta), *args], check=True, capture_output=True)


def _criar_repo(pasta: Path, arquivos: dict[str, str]) -> None:
    pasta.mkdir(parents=True)
    _git(pasta, "init", "-q", "-b", "main")
    for nome, conteudo in arquivos.items():
        (pasta / nome).write_text(conteudo)
    _git(pasta, "add", "-A")
    _git(
        pasta, "-c", "user.name=t", "-c", "user.email=t@t",
        "-c", "commit.gpgsign=false", "commit", "-q", "-m", "x",
    )


class InterpretarTest(unittest.TestCase):
    def test_le_branch_remoto_e_arquivos(self):
        saida = "\0".join([
            "# branch.oid abc",
            "# branch.head main",
            "# branch.upstream origin/main",
            "# branch.ab +2 -1",
            "1 .M N... 100644 100644 100644 aaa bbb a.py",
            "1 .M N... 100644 100644 100644 aaa bbb meu arquivo.py",
            "2 R. N... 100644 100644 100644 aaa bbb R100 novo.py",
            "velho.py",
            "u UU N... 100644 100644 100644 100644 h1 h2 h3 conflito.py",
            "? solto.txt",
            "",
        ])
        e = gs.interpretar(saida, "proj")
        self.assertEqual(e.branch, "main")
        self.assertEqual((e.a_frente, e.atras), (2, 1))
        self.assertEqual(
            e.modificados, ("a.py", "meu arquivo.py", "novo.py", "conflito.py")
        )
        self.assertEqual(e.novos, ("solto.txt",))
        self.assertEqual(e.alteracoes, 5)

    def test_sem_remoto_fica_none(self):
        e = gs.interpretar("# branch.oid abc\0# branch.head main\0", "p")
        self.assertIsNone(e.a_frente)
        self.assertIsNone(e.atras)
        self.assertEqual(e.alteracoes, 0)

    def test_head_solto(self):
        e = gs.interpretar("# branch.head (detached)\0", "p")
        self.assertEqual(e.branch, "sem branch (HEAD solto)")


class TextoTest(unittest.TestCase):
    def _estado(self, nome="proj", mod=(), novos=(), ab=(0, 0)):
        return gs.Estado(nome, "main", ab[0] if ab else None,
                         ab[1] if ab else None, tuple(mod), tuple(novos))

    def test_resumo_geral_so_os_sujos(self):
        estados = [
            self._estado("reabilita360", mod=["a"]),
            self._estado("leonidas", mod=["a", "b"], novos=["c"]),
            self._estado("limpo"),
        ]
        self.assertEqual(
            gs.resumo_geral(estados, []),
            "leonidas (3 alterações), reabilita360 (1 alteração). Os demais estão limpos.",
        )

    def test_resumo_geral_tudo_limpo_e_vazio(self):
        self.assertEqual(
            gs.resumo_geral([self._estado()], []), "Todos os projetos estão limpos."
        )
        self.assertIn("nenhum repositório", gs.resumo_geral([], []))

    def test_resumo_geral_cita_falhas(self):
        self.assertIn("Não consegui ler: quebrado.", gs.resumo_geral([self._estado()], ["quebrado"]))

    def test_resumo_projeto_com_arquivos_e_remoto(self):
        e = self._estado(
            "leonidas",
            mod=["a.py", "b.py", "c.py"],
            novos=["d.py", "e.py", "f.py"],
            ab=(2, 1),
        )
        self.assertEqual(
            gs.resumo_projeto(e),
            "leonidas, branch main; 2 commits à frente do remoto e 1 commit atrás do remoto; "
            "3 modificados e 3 novos: a.py, b.py, c.py, d.py, e.py, e mais 1.",
        )

    def test_resumo_projeto_limpo_e_sem_remoto(self):
        e = gs.Estado("p", "dev", None, None, (), ())
        self.assertEqual(gs.resumo_projeto(e), "p, branch dev; sem remoto configurado; sem alterações.")
        self.assertIn("em dia com o remoto", gs.resumo_projeto(self._estado()))

    def test_escolher_ignora_acento_espaco_e_caixa(self):
        repos = [Path("/h/Reabilita360"), Path("/h/leonidas"), Path("/h/leonidas-site")]
        self.assertEqual(gs.escolher("reabilita 360", repos), [Path("/h/Reabilita360")])
        self.assertEqual(gs.escolher("Leonidas", repos), [Path("/h/leonidas")])
        self.assertEqual(gs.escolher("site", repos), [Path("/h/leonidas-site")])
        self.assertEqual(gs.escolher("", repos), [])


class AcharTest(unittest.TestCase):
    def test_acha_ate_tres_niveis_e_ignora_ocultas(self):
        raiz = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for caminho in ["a", "b/c", "d/e/f", "g/h/i/j", ".oculta/x", "node_modules/y"]:
            (raiz / caminho / ".git").mkdir(parents=True)
        (raiz / "wt").mkdir()
        (raiz / "wt" / ".git").write_text("gitdir: /outro")
        nomes = [str(p.relative_to(raiz)) for p in gs.achar_repositorios(raiz)]
        self.assertEqual(sorted(nomes), ["a", "b/c", "d/e/f", "wt"])


class ConsultarTest(unittest.TestCase):
    def test_usa_git_sem_shell_e_sem_travar(self):
        with mock.patch.object(gs.subprocess, "run") as run:
            run.return_value = mock.Mock(returncode=0, stdout=b"# branch.head main\0")
            gs.consultar(Path("/x/proj"))
        comando = run.call_args.args[0]
        self.assertIsInstance(comando, list)
        self.assertIn("--no-optional-locks", comando)
        self.assertNotIn("shell", run.call_args.kwargs)
        self.assertEqual(run.call_args.kwargs["timeout"], gs.TIMEOUT_S)

    def test_timeout_e_erro_viram_none(self):
        with mock.patch.object(
            gs.subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 5)
        ):
            self.assertIsNone(gs.consultar(Path("/x")))
        with mock.patch.object(
            gs.subprocess, "run", return_value=mock.Mock(returncode=128, stdout=b"")
        ):
            self.assertIsNone(gs.consultar(Path("/x")))


@unittest.skipUnless(TEM_GIT, "git não instalado")
class GitRealTest(unittest.TestCase):
    def setUp(self):
        self.raiz = Path(self.enterContext(tempfile.TemporaryDirectory()))
        _criar_repo(self.raiz / "sujo", {"a.txt": "1"})
        (self.raiz / "sujo" / "a.txt").write_text("2")
        (self.raiz / "sujo" / "novo.txt").write_text("n")
        _criar_repo(self.raiz / "limpo", {"b.txt": "1"})

    def test_consultar_repo_real(self):
        e = gs.consultar(self.raiz / "sujo")
        self.assertEqual(e.branch, "main")
        self.assertEqual(e.modificados, ("a.txt",))
        self.assertEqual(e.novos, ("novo.txt",))
        self.assertIsNone(e.a_frente)

    def test_texto_geral(self):
        self.assertEqual(
            gs.texto(raiz=self.raiz), "sujo (2 alterações). Os demais estão limpos."
        )

    def test_texto_de_um_projeto(self):
        self.assertEqual(
            gs.texto("sujo", raiz=self.raiz),
            "sujo, branch main; sem remoto configurado; "
            "1 modificado e 1 novo: a.txt, novo.txt.",
        )
        self.assertIn("sem alterações", gs.texto("limpo", raiz=self.raiz))
        self.assertIn("Não achei", gs.texto("inexistente", raiz=self.raiz))

    def test_nao_altera_o_repositorio(self):
        antes = subprocess.run(
            ["git", "-C", str(self.raiz / "sujo"), "status", "--porcelain"],
            capture_output=True, text=True,
        ).stdout
        gs.texto(raiz=self.raiz)
        depois = subprocess.run(
            ["git", "-C", str(self.raiz / "sujo"), "status", "--porcelain"],
            capture_output=True, text=True,
        ).stdout
        self.assertEqual(antes, depois)