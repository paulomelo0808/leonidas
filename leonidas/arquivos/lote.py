"""Copiar ou mover vários arquivos de uma pasta de uma vez, por categoria."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from leonidas.arquivos.acoes import ErroAcao, ErroConflito
from leonidas.texto import normalizar

MAXIMO = 200  # arquivos por vez; acima disso não é tarefa para fazer por voz


@dataclass(frozen=True)
class Categoria:
    singular: str
    plural: str
    extensoes: frozenset[str]


CATEGORIAS = {
    "pdf": Categoria("PDF", "PDFs", frozenset({".pdf"})),
    "imagem": Categoria(
        "imagem", "imagens",
        frozenset({".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".heic"}),
    ),
    "video": Categoria(
        "vídeo", "vídeos", frozenset({".mp4", ".mkv", ".avi", ".mov", ".webm"})
    ),
    "musica": Categoria(
        "música", "músicas", frozenset({".mp3", ".wav", ".flac", ".ogg", ".m4a"})
    ),
    "zip": Categoria(
        "arquivo compactado", "arquivos compactados",
        frozenset({".zip", ".rar", ".7z", ".tar", ".gz", ".tgz", ".bz2", ".xz"}),
    ),
    "planilha": Categoria(
        "planilha", "planilhas", frozenset({".xls", ".xlsx", ".ods", ".csv"})
    ),
    "apresentacao": Categoria(
        "apresentação", "apresentações", frozenset({".ppt", ".pptx", ".odp"})
    ),
    "texto": Categoria(
        "texto", "textos", frozenset({".txt", ".md", ".doc", ".docx", ".odt", ".rtf"})
    ),
}

# O que se fala (sem acento, minúsculo) -> categoria.
_APELIDOS = {
    "pdf": "pdf", "pdfs": "pdf",
    "imagem": "imagem", "imagens": "imagem", "foto": "imagem", "fotos": "imagem",
    "video": "video", "videos": "video",
    "musica": "musica", "musicas": "musica", "audio": "musica", "audios": "musica",
    "zip": "zip", "zips": "zip", "compactado": "zip", "compactados": "zip",
    "planilha": "planilha", "planilhas": "planilha",
    "apresentacao": "apresentacao", "apresentacoes": "apresentacao",
    "texto": "texto", "textos": "texto",
}


@dataclass(frozen=True)
class Resultado:
    feitos: int
    ja_existiam: int
    falhas: int


def categoria(falado: str) -> Categoria | None:
    chave = _APELIDOS.get(normalizar(falado))
    return CATEGORIAS[chave] if chave else None


def nomes_falados() -> str:
    plurais = [c.plural for c in CATEGORIAS.values()]
    return ", ".join(plurais[:-1]) + " e " + plurais[-1]


def encontrar(pasta: Path, tipo: Categoria) -> list[Path]:
    """Arquivos da categoria direto dentro da pasta (sem ocultos, links ou subpastas)."""
    achados = []
    try:
        with os.scandir(pasta) as entradas:
            for entrada in entradas:
                if entrada.name.startswith(".") or entrada.is_symlink():
                    continue
                if (
                    entrada.is_file(follow_symlinks=False)
                    and Path(entrada.name).suffix.lower() in tipo.extensoes
                ):
                    achados.append(Path(entrada.path))
    except OSError:
        return []
    return sorted(achados, key=lambda caminho: caminho.name.casefold())


def executar(
    operacao: Callable[[Path, Path, Path], Path],
    arquivos: list[Path],
    destino: Path,
    home: Path,
) -> Resultado:
    """Aplica copiar ou mover a cada arquivo; o que falha não derruba os outros."""
    feitos = conflitos = falhas = 0
    for arquivo in arquivos:
        try:
            operacao(arquivo, destino, home)
        except ErroConflito:
            conflitos += 1
        except ErroAcao:
            falhas += 1
        else:
            feitos += 1
    return Resultado(feitos, conflitos, falhas)