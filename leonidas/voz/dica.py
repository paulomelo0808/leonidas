"""Dica de vocabulário do Whisper, montada a partir dos apps instalados."""
import re

from leonidas.apps.indice import obter_indice
from leonidas.memoria import projetos

# Verbos e palavras fixas dos comandos de voz, inclusive os de arquivos e pastas.
VERBOS = (
    "Abra, feche, maximize, minimize, restaure, copie, mova, exclua, apague, "
    "pasta, arquivo, Downloads, Documentos, Leonidas, README, requirements, git status, "
    "anota, decidi, coloca em decisões, arquitetura, estado atual, próximo passo, "
    "desfaz a anotação, "
    "crie, renomeie, compacte, extraia, recupere, esvazie, lixeira, "
    "toca, pausa, próxima, anterior, volume, Spotify, que música é essa, "
)


LIMITE_CARACTERES = 500  # o Whisper aproveita ~224 tokens da dica
MAXIMO_NOME = 20


def _limpar(nome: str) -> str:
    nome = re.sub(r"\s*\(.*?\)", "", nome).strip()
    return re.sub(r"^(Google|GNOME)\s+", "", nome)


def montar_dica(nomes, limite: int = LIMITE_CARACTERES, fixas: str = VERBOS) -> str:
    """Palavras fixas + nomes de apps (sem repetição, curtos primeiro, até o limite)."""
    vistos: dict[str, str] = {}
    for nome in map(_limpar, nomes):
        if nome and len(nome) <= MAXIMO_NOME:
            vistos.setdefault(nome.casefold(), nome)
    escolhidos: list[str] = []
    tamanho = len(fixas) + 3
    for nome in sorted(vistos.values(), key=lambda n: (len(n), n.casefold())):
        if tamanho + len(nome) + 2 > limite:
            break
        escolhidos.append(nome)
        tamanho += len(nome) + 2
    if not escolhidos:
        return f"{fixas}."
    return f"{fixas}: {', '.join(escolhidos)}."


def _nomes_dos_projetos() -> list[str]:
    """Projetos do vault e seus apelidos, sem repetir o que já está nas palavras fixas."""
    ja = {p.casefold() for p in VERBOS.split(", ")}
    nomes = (n for p in projetos.listar() for n in p.nomes() if "." not in n)
    return [n for n in dict.fromkeys(nomes) if n.casefold() not in ja]


def dica_dos_apps() -> str:
    fixas = ", ".join([VERBOS, *_nomes_dos_projetos()])
    return montar_dica((app.nome_falado or app.nome for app in obter_indice()), fixas=fixas)