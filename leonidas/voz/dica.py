"""Dica de vocabulário do Whisper, montada a partir dos apps instalados."""
import re

from leonidas.apps.indice import obter_indice

VERBOS = "Abra, feche, maximize, minimize, restaure"
LIMITE_CARACTERES = 500  # o Whisper aproveita ~224 tokens da dica
MAXIMO_NOME = 20


def _limpar(nome: str) -> str:
    nome = re.sub(r"\s*\(.*?\)", "", nome).strip()
    return re.sub(r"^(Google|GNOME)\s+", "", nome)


def montar_dica(nomes, limite: int = LIMITE_CARACTERES) -> str:
    """Verbos fixos + nomes de apps (sem repetição, curtos primeiro, até o limite)."""
    vistos: dict[str, str] = {}
    for nome in map(_limpar, nomes):
        if nome and len(nome) <= MAXIMO_NOME:
            vistos.setdefault(nome.casefold(), nome)
    escolhidos: list[str] = []
    tamanho = len(VERBOS) + 3
    for nome in sorted(vistos.values(), key=lambda n: (len(n), n.casefold())):
        if tamanho + len(nome) + 2 > limite:
            break
        escolhidos.append(nome)
        tamanho += len(nome) + 2
    if not escolhidos:
        return f"{VERBOS}."
    return f"{VERBOS}: {', '.join(escolhidos)}."


def dica_dos_apps() -> str:
    return montar_dica(app.nome_falado or app.nome for app in obter_indice())