"""Lixeira do GNOME: listar, abrir, esvaziar e recuperar (só itens da home)."""

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from leonidas.arquivos import acoes, historico
from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.raizes import dentro_da_home

TEMPO = 30  # segundos

_LISTAR = [
    "gio", "list", "-a",
    "standard::name,trash::orig-path,trash::deletion-date",
    "trash:///",
]
_ABRIR = [
    "systemd-run", "--user", "--scope", "--quiet", "--collect", "--",
    "gio", "open", "trash:///",
]
_ATRIBUTOS = re.compile(r"trash::orig-path=(.*) trash::deletion-date=(\S+)\s*$")
_BYTE = re.compile(r"\\x([0-9a-fA-F]{2})")


@dataclass(frozen=True)
class ItemLixeira:
    nome: str  # nome dentro de trash:///
    original: Path  # onde estava antes de ir para a lixeira
    apagado_em: str  # data ISO; só serve para ordenar


def _texto(escapado: str) -> str:
    """O gio escreve bytes fora do ASCII como \\xNN; devolve o texto de verdade."""
    dados = bytearray()
    pos = 0
    for achado in _BYTE.finditer(escapado):
        dados += escapado[pos : achado.start()].encode()
        dados.append(int(achado.group(1), 16))
        pos = achado.end()
    dados += escapado[pos:].encode()
    return dados.decode("utf-8", errors="replace")


def _rodar(comando, rodar, mensagem: str, **extra) -> str:
    try:
        resultado = rodar(
            comando,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=TEMPO,
            **extra,
        )
    except (OSError, subprocess.TimeoutExpired) as erro:
        raise ErroAcao(mensagem) from erro
    if resultado.returncode != 0:
        raise ErroAcao(mensagem)
    return resultado.stdout or ""


def _ler(rodar) -> list[tuple[str, Path | None, str]]:
    """Todos os itens da lixeira: (nome, local original ou None, data)."""
    saida = _rodar(_LISTAR, rodar, "Não consegui ler a lixeira.")
    itens = []
    for linha in saida.splitlines():
        if not linha.strip():
            continue
        partes = linha.split("\t")
        nome = _texto(partes[0])
        achado = _ATRIBUTOS.search(partes[-1])
        if achado is None:
            itens.append((nome, None, ""))
        else:
            itens.append((nome, Path(_texto(achado.group(1))), achado.group(2)))
    return itens


def contar(rodar=subprocess.run) -> int:
    """Quantos itens há na lixeira, de todos os discos."""
    return len(_ler(rodar))


def listar(home: Path, rodar=subprocess.run) -> list[ItemLixeira]:
    """Itens que estavam na home, do mais recente para o mais antigo."""
    home = Path(home)
    itens = [
        ItemLixeira(nome, original, data)
        for nome, original, data in _ler(rodar)
        if original is not None and dentro_da_home(original, home)
    ]
    return sorted(itens, key=lambda i: (i.apagado_em, i.nome), reverse=True)


def ultimo(home: Path, rodar=subprocess.run) -> ItemLixeira | None:
    itens = listar(home, rodar)
    return itens[0] if itens else None


def recuperar(item: ItemLixeira, home: Path, rodar=subprocess.run) -> Path:
    """Devolve o item ao lugar de origem, sem sobrescrever nada."""
    home, original = Path(home), item.original
    if not dentro_da_home(original, home):
        raise ErroAcao("Só recupero arquivos da sua pasta pessoal.")
    if original.exists() or original.is_symlink():
        raise ErroAcao(f"Já existe {original.name} em {original.parent.name}.")
    _rodar(
        ["gio", "trash", "--restore", "--", "trash:///" + quote(item.nome)],
        rodar,
        f"Não consegui recuperar {original.name}.",
    )
    historico.HISTORICO.registrar(
        historico.Entrada(
            f"Desfazer: mandar {original.name} de volta para a lixeira?",
            f"Mandei {original.name} de volta para a lixeira.",
            lambda: acoes.lixeira(original, home),
        )
    )
    return original


def esvaziar(rodar=subprocess.run) -> None:
    """Apaga TUDO da lixeira, de todos os discos; não tem volta."""
    _rodar(["gio", "trash", "--empty"], rodar, "Não consegui esvaziar a lixeira.")


def abrir(rodar=subprocess.run) -> None:
    _rodar(_ABRIR, rodar, "Não consegui abrir a lixeira.", start_new_session=True)
