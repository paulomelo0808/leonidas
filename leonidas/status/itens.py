import unicodedata

from leonidas.status import falas, medidas

ITENS = {
    "ram": (medidas.ram, falas.falar_ram),
    "cpu": (medidas.cpu, falas.falar_cpu),
    "disco": (medidas.disco, falas.falar_disco),
    "internet": (medidas.internet, falas.falar_internet),
    "ip": (medidas.ip, falas.falar_ip),
    "processos": (medidas.processos, falas.falar_processos),
    "leo": (medidas.leo, falas.falar_leo),
    "erros_leo": (medidas.erros_leo, falas.falar_erros),
}

SINONIMOS_POR_ITEM = {
    "ram": ("ram", "memoria"),
    "cpu": ("cpu", "processador"),
    "disco": ("espaco", "disco", "armazenamento"),
    "internet": ("internet", "conexao", "rede"),
    "ip": ("ip", "endereco"),
    "processos": ("processos",),
    "leo": ("leo", "leonidas"),
    "erros_leo": ("erros",),
}

SINONIMOS = {s: item for item, lista in SINONIMOS_POR_ITEM.items() for s in lista}

_ACENTOS = {"a": "[aáàâã]", "e": "[eéê]", "i": "[ií]", "o": "[oóô]", "u": "[uú]", "c": "[cç]"}


def canonico(texto: str) -> str:
    """'L.E.O.' -> 'leo', 'Memória' -> 'memoria'."""
    sem_acento = unicodedata.normalize("NFD", texto.lower())
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return "".join(c for c in sem_acento if c not in ". ")


def _tolerante(palavra: str) -> str:
    return "".join(_ACENTOS.get(c, c) for c in palavra)


PADRAO_ITENS = "|".join(
    _tolerante(s) for s in sorted(SINONIMOS, key=len, reverse=True)
)