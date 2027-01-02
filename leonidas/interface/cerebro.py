"""Leitura do vault para a aba Cérebro: listar, buscar e abrir. Não escreve nada."""
from leonidas.memoria import notas

TERMO_MAXIMO = 100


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
