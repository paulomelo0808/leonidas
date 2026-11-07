"""Pastas conhecidas e limite da home para as ações de arquivos."""

import re
from pathlib import Path

# Nome falado (sem acento, minúsculo) de cada pasta padrão do usuário.
_NOMES = {
    "XDG_DESKTOP_DIR": ("area de trabalho", "desktop"),
    "XDG_DOWNLOAD_DIR": ("downloads", "download"),
    "XDG_DOCUMENTS_DIR": ("documentos",),
    "XDG_PICTURES_DIR": ("imagens", "fotos"),
    "XDG_MUSIC_DIR": ("musicas", "musica"),
    "XDG_VIDEOS_DIR": ("videos",),
}
_LINHA = re.compile(r'^(XDG_\w+_DIR)="(.*)"$')


def dentro_da_home(caminho: Path, home: Path) -> bool:
    """True se o caminho, já resolvido (symlinks e ..), fica dentro da home."""
    try:
        return Path(caminho).resolve().is_relative_to(Path(home).resolve())
    except (OSError, RuntimeError):
        return False


def _ler_user_dirs(home: Path) -> dict[str, Path]:
    arquivo = home / ".config" / "user-dirs.dirs"
    try:
        texto = arquivo.read_text(encoding="utf-8")
    except OSError:
        return {}
    pastas = {}
    for linha in texto.splitlines():
        achou = _LINHA.match(linha.strip())
        if achou:
            caminho = achou.group(2).replace("$HOME", str(home))
            pastas[achou.group(1)] = Path(caminho)
    return pastas


def pastas_conhecidas(home: Path) -> dict[str, Path]:
    """Nome falado -> pasta, só das que existem e ficam dentro da home."""
    home = Path(home)
    lidas = _ler_user_dirs(home)
    pastas = {"home": home, "pasta pessoal": home, "pessoal": home}
    for chave, nomes in _NOMES.items():
        caminho = lidas.get(chave)
        if caminho is None or caminho == home or not caminho.is_dir():
            continue
        if not dentro_da_home(caminho, home):
            continue
        for nome in nomes:
            pastas[nome] = caminho
    return pastas