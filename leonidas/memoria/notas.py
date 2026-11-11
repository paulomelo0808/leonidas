"""Acesso de leitura ao vault do Leonidas (leo-cerebro)."""
import os
import re
import unicodedata
from pathlib import Path

LIMITE_BYTES = 200_000
_FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)


def vault(raiz: Path | None = None) -> Path:
    if raiz is not None:
        return Path(raiz)
    return Path(os.environ.get("LEONIDAS_VAULT", "~/leo-cerebro")).expanduser()


def sem_acentos(texto: str) -> str:
    """Minúsculas e sem acentos."""
    base = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in base if not unicodedata.combining(c))


def chave(texto: str) -> str:
    """Forma de comparar nomes: sem acentos, espaços, hífens ou sublinhados."""
    return re.sub(r"[\s_\-]+", "", sem_acentos(texto))


def _cabe(caminho: Path) -> bool:
    try:
        return caminho.stat().st_size <= LIMITE_BYTES
    except OSError:
        return False


def listar_notas(base: Path):
    """Todas as notas .md do vault, ignorando pastas e arquivos ocultos."""
    for pasta, subpastas, arquivos in os.walk(base):
        subpastas[:] = sorted(s for s in subpastas if not s.startswith("."))
        for nome in sorted(arquivos):
            caminho = Path(pasta) / nome
            if nome.endswith(".md") and not nome.startswith(".") and _cabe(caminho):
                yield caminho


def corpo(caminho: Path) -> str:
    """Conteúdo da nota sem o frontmatter."""
    try:
        bruto = caminho.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return _FRONTMATTER.sub("", bruto, count=1).strip()
