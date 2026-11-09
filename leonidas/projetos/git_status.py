"""Estado do git dos projetos na pasta pessoal (somente leitura).

Só roda `git status` (sem shell, com timeout e sem travar o repositório).
"""
from __future__ import annotations

import os
import re
import subprocess
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

PROFUNDIDADE = 3
TIMEOUT_S = 5
MAX_NOMES = 5
IGNORADAS = {"node_modules", "venv", "__pycache__", "snap", "site-packages"}


@dataclass(frozen=True)
class Estado:
    nome: str
    branch: str
    a_frente: int | None
    atras: int | None
    modificados: tuple[str, ...]
    novos: tuple[str, ...]

    @property
    def alteracoes(self) -> int:
        return len(self.modificados) + len(self.novos)


def achar_repositorios(raiz: Path, profundidade: int = PROFUNDIDADE) -> list[Path]:
    """Pastas com .git até `profundidade` níveis abaixo de `raiz` (sem ocultas)."""
    achados: list[Path] = []
    _varrer(raiz, profundidade, achados)
    return sorted(achados, key=lambda p: (p.name.lower(), str(p)))


def _varrer(pasta: Path, restante: int, achados: list[Path]) -> None:
    if restante <= 0:
        return
    try:
        with os.scandir(pasta) as it:
            filhas = []
            for e in it:
                if e.name.startswith(".") or e.name in IGNORADAS:
                    continue
                try:
                    if e.is_dir(follow_symlinks=False):
                        filhas.append(Path(e.path))
                except OSError:
                    continue
    except OSError:
        return
    for filha in sorted(filhas):
        if (filha / ".git").exists():
            achados.append(filha)
        else:
            _varrer(filha, restante - 1, achados)


def interpretar(saida: str, nome: str) -> Estado:
    """Lê a saída de `git status --porcelain=v2 --branch -z`."""
    branch = "?"
    a_frente: int | None = None
    atras: int | None = None
    modificados: list[str] = []
    novos: list[str] = []
    registros = saida.split("\0")
    i = 0
    while i < len(registros):
        reg = registros[i]
        i += 1
        if reg.startswith("# branch.head "):
            branch = reg[len("# branch.head "):]
        elif reg.startswith("# branch.ab "):
            m = re.match(r"# branch\.ab \+(\d+) -(\d+)", reg)
            if m:
                a_frente, atras = int(m[1]), int(m[2])
        elif reg.startswith("1 "):
            _juntar(modificados, reg, 8)
        elif reg.startswith("2 "):
            _juntar(modificados, reg, 9)
            i += 1  # o caminho original vem no registro seguinte
        elif reg.startswith("u "):
            _juntar(modificados, reg, 10)
        elif reg.startswith("? "):
            novos.append(reg[2:])
    if branch == "(detached)":
        branch = "sem branch (HEAD solto)"
    return Estado(nome, branch, a_frente, atras, tuple(modificados), tuple(novos))


def _juntar(lista: list[str], registro: str, indice: int) -> None:
    partes = registro.split(" ", indice)
    if len(partes) > indice:
        lista.append(partes[indice])


def consultar(repo: Path, timeout: float = TIMEOUT_S) -> Estado | None:
    env = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_OPTIONAL_LOCKS": "0",
        "LC_ALL": "C",
    }
    comando = [
        "git", "--no-optional-locks", "-C", str(repo),
        "status", "--porcelain=v2", "--branch", "-z", "--untracked-files=normal",
    ]
    try:
        r = subprocess.run(
            comando, capture_output=True, timeout=timeout, env=env,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return interpretar(r.stdout.decode("utf-8", errors="replace"), repo.name)


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def resumo_geral(estados: list[Estado], falhas: list[str]) -> str:
    if not estados and not falhas:
        return "Não achei nenhum repositório git na pasta pessoal."
    sujos = sorted(
        (e for e in estados if e.alteracoes), key=lambda e: (-e.alteracoes, e.nome)
    )
    if not sujos:
        frase = "Todos os projetos estão limpos."
    else:
        partes = ", ".join(
            f"{e.nome} ({_plural(e.alteracoes, 'alteração', 'alterações')})"
            for e in sujos
        )
        frase = partes + "."
        if len(estados) > len(sujos):
            frase += " Os demais estão limpos."
    if falhas:
        frase += " Não consegui ler: " + ", ".join(falhas) + "."
    return frase


def resumo_projeto(e: Estado) -> str:
    if e.a_frente is None or e.atras is None:
        remoto = "sem remoto configurado"
    elif e.a_frente == 0 and e.atras == 0:
        remoto = "em dia com o remoto"
    else:
        partes = []
        if e.a_frente:
            partes.append(
                f"{_plural(e.a_frente, 'commit', 'commits')} à frente do remoto"
            )
        if e.atras:
            partes.append(f"{_plural(e.atras, 'commit', 'commits')} atrás do remoto")
        remoto = " e ".join(partes)

    if not e.alteracoes:
        arquivos = "sem alterações"
    else:
        contagens = []
        if e.modificados:
            contagens.append(_plural(len(e.modificados), "modificado", "modificados"))
        if e.novos:
            contagens.append(_plural(len(e.novos), "novo", "novos"))
        nomes = (e.modificados + e.novos)[:MAX_NOMES]
        arquivos = " e ".join(contagens) + ": " + ", ".join(nomes)
        extra = e.alteracoes - len(nomes)
        if extra > 0:
            arquivos += f", e mais {extra}"
    return f"{e.nome}, branch {e.branch}; {remoto}; {arquivos}."


def _normalizar(texto: str) -> str:
    base = unicodedata.normalize("NFKD", texto.lower())
    base = "".join(c for c in base if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", base)


def escolher(nome: str, repos: list[Path]) -> list[Path]:
    """Repositórios que casam com o nome falado (sem acento, espaço ou símbolo)."""
    alvo = _normalizar(nome)
    if not alvo:
        return []
    exatos = [r for r in repos if _normalizar(r.name) == alvo]
    if exatos:
        return exatos
    return [r for r in repos if alvo in _normalizar(r.name)]


def texto(projeto: str = "", raiz: Path | None = None) -> str:
    raiz = raiz or Path.home()
    repos = achar_repositorios(raiz)
    projeto = projeto.strip()
    if projeto:
        achados = escolher(projeto, repos)
        if not achados:
            return f"Não achei um projeto chamado {projeto}."
        if len(achados) > 1:
            onde = ", ".join(str(r.relative_to(raiz)) for r in achados)
            return f"Achei {len(achados)} projetos assim: {onde}. Diga qual."
        estado = consultar(achados[0])
        if estado is None:
            return f"Não consegui ler o git de {achados[0].name} agora."
        return resumo_projeto(estado)

    with ThreadPoolExecutor(max_workers=4) as pool:
        resultados = list(pool.map(consultar, repos))
    estados = [e for e in resultados if e is not None]
    falhas = [r.name for r, e in zip(repos, resultados) if e is None]
    return resumo_geral(estados, falhas)