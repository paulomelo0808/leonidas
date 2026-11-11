"""Estado de um projeto: lê 'Estado Atual' e 'Próximos Passos' do vault."""
import re
from pathlib import Path

from leonidas.memoria.notas import chave, corpo, vault

PASTA = "10-Projetos"
NOTAS = (("Estado Atual", "Estado atual"), ("Próximos Passos", "Próximos passos"))
LIMITE_NOTA = 1200
_TITULO = re.compile(r"\A#\s.*\n?")


def _projetos(base: Path) -> list[Path]:
    pasta = base / PASTA
    if not pasta.is_dir():
        return []
    return sorted(p for p in pasta.iterdir() if p.is_dir())


def _achar(base: Path, nome: str) -> Path | None:
    alvo = chave(nome)
    projetos = _projetos(base)
    for p in projetos:
        if chave(p.name) == alvo:
            return p
    if len(alvo) >= 4:
        for p in projetos:
            if alvo in chave(p.name):
                return p
    return None


def _resumo(caminho: Path) -> str:
    if not caminho.is_file():
        return ""
    texto = _TITULO.sub("", corpo(caminho), count=1).strip()
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    if len(texto) > LIMITE_NOTA:
        texto = texto[:LIMITE_NOTA].rstrip() + "…"
    return texto


def _lista(base: Path) -> str:
    nomes = [p.name for p in _projetos(base)]
    if not nomes:
        return "O cérebro ainda não tem projetos."
    return "Projetos que conheço: " + ", ".join(nomes) + "."


def texto(projeto: str, raiz: Path | None = None) -> str:
    base = vault(raiz)
    if not projeto.strip():
        return _lista(base)
    pasta = _achar(base, projeto)
    if pasta is None:
        return f"Não achei o projeto {projeto.strip()}. " + _lista(base)
    partes = []
    for arquivo, rotulo in NOTAS:
        conteudo = _resumo(pasta / f"{arquivo}.md")
        partes.append(f"{rotulo} de {pasta.name}:\n{conteudo or 'ainda vazio.'}")
    return "\n\n".join(partes)
