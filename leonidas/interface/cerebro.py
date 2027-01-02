"""Leitura do vault para a aba Cérebro: listar, buscar e abrir. Não escreve nada."""
import re

from leonidas.memoria import notas

TERMO_MAXIMO = 100
_CODIGO = re.compile(r"^```.*?(?:^```|\Z)|`[^`\n]*`", re.DOTALL | re.MULTILINE)
_LIGACAO = re.compile(r"\[\[([^\[\]\n]+)\]\]")


def _indice(raiz=None) -> dict:
    """Caminho relativo -> arquivo. Só o que está aqui pode ser aberto."""
    base = notas.vault(raiz)
    dentro = base.resolve()
    return {
        c.relative_to(base).as_posix(): c
        for c in notas.listar_notas(base)
        if c.resolve().is_relative_to(dentro)  # atalho para fora do vault não entra
    }


def listar(termo: str = "", raiz=None) -> list[str]:
    """Notas cujo caminho ou texto contém o termo, sem ligar para acentos."""
    procurado = notas.sem_acentos(termo.strip()[:TERMO_MAXIMO])
    return sorted(
        nome for nome, caminho in _indice(raiz).items()
        if not procurado
        or procurado in notas.sem_acentos(nome)
        or procurado in notas.sem_acentos(notas.corpo(caminho))
    )


def abrir(nome: str, raiz=None) -> str | None:
    caminho = _indice(raiz).get(nome)
    return None if caminho is None else notas.corpo(caminho)


def _alvos(texto: str) -> list[str]:
    """O que está entre [[ ]] fora de código, sem o rótulo (|) e sem a seção (#)."""
    achados = _LIGACAO.findall(_CODIGO.sub("", texto))
    limpos = (a.split("|")[0].split("#")[0].strip().rstrip("\\") for a in achados)
    return list(dict.fromkeys(a for a in limpos if a))


def _resolver(alvo: str, origem: str, nomes) -> str | None:
    """A nota de um link. Com nomes repetidos, vale a da mesma pasta, depois a mais rasa."""
    procurado = "/" + notas.sem_acentos(alvo.removesuffix(".md"))
    achados = [n for n in nomes if f"/{notas.sem_acentos(n[:-3])}".endswith(procurado)]
    pasta = origem.rpartition("/")[0]
    return min(
        achados,
        key=lambda n: (f"/{notas.sem_acentos(n[:-3])}" != procurado
                       if "/" in alvo else False,
                       n.rpartition("/")[0] != pasta, n.count("/"), n),
        default=None,
    )


def ligacoes(nome: str, raiz=None) -> tuple[dict, list[str]]:
    """(link escrito na nota -> nota ou None, notas que apontam para ela)."""
    indice = _indice(raiz)
    if nome not in indice:
        return {}, []
    saidas = {a: _resolver(a, nome, indice) for a in _alvos(notas.corpo(indice[nome]))}
    citada_por = sorted(
        outra for outra, caminho in indice.items()
        if outra != nome
        and any(_resolver(a, outra, indice) == nome for a in _alvos(notas.corpo(caminho)))
    )
    return saidas, citada_por


def grafo(raiz=None) -> tuple[list[str], list[list[int]]]:
    """(notas, pares de posições ligadas), sem direção, sem repetição e sem laço."""
    indice = _indice(raiz)
    nomes = sorted(indice)
    posicao = {nome: i for i, nome in enumerate(nomes)}
    pares = set()
    for nome in nomes:
        for alvo in _alvos(notas.corpo(indice[nome])):
            destino = _resolver(alvo, nome, indice)
            if destino and destino != nome:
                pares.add(tuple(sorted((posicao[nome], posicao[destino]))))
    return nomes, [list(p) for p in sorted(pares)]
