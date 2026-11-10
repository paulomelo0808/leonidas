"""Pronúncia para a fala: só o que já foi testado de ouvido com a voz do Leo."""
import re

# Unidades depois de um número: (singular, plural).
UNIDADES = {
    "kb": ("kilobyte", "kilobytes"),
    "mb": ("megabyte", "megabytes"),
    "gb": ("gigabyte", "gigabytes"),
    "tb": ("terabyte", "terabytes"),
    "khz": ("quilohertz", "quilohertz"),
    "mhz": ("megahertz", "megahertz"),
    "ghz": ("gigahertz", "gigahertz"),
}

# Nomes que o Piper lê melhor com outra grafia (testado de ouvido).
PRONUNCIAS = {
    "python": "pai ton",
    "llama": "lhama",
}

_RE_UNIDADE = re.compile(
    r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(" + "|".join(UNIDADES) + r")(?!\w)", re.I
)
_RE_UNDERSCORE = re.compile(r"(?<=\w)_(?=\w)")
_RE_PALAVRA = re.compile(
    r"(?<!\w)(" + "|".join(map(re.escape, PRONUNCIAS)) + r")(?!\w)", re.I
)
_RE_RAM = re.compile(r"(?<!\w)RAM(?!\w)")  # o Piper soletra; aqui se fala "ram"


def _unidade(m: re.Match) -> str:
    numero, unidade = m.group(1), m.group(2).lower()
    singular, plural = UNIDADES[unidade]
    return f"{numero} {singular if numero == '1' else plural}"


def preparar_pronuncia(texto: str) -> str:
    """Deixa o texto do jeito que o Piper fala bem: unidades, RAM e nomes."""
    texto = _RE_UNIDADE.sub(_unidade, texto)
    texto = _RE_UNDERSCORE.sub(" ", texto)
    texto = _RE_PALAVRA.sub(lambda m: PRONUNCIAS[m.group(1).lower()], texto)
    return _RE_RAM.sub("ram", texto)
