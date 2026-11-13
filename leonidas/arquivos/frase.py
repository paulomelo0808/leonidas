"""Tira nome e destino das frases de criar e renomear, sem perder maiúsculas e acentos."""

import re

_VERBO = re.compile(
    r"^\s*\S+\s+(?:(?:uma?|a|o)\s+)?(?:(?:nova|novo)\s+)?(?:pasta|arquivo)\s+"
    r"(?:(?:chamad[ao]|com o nome|de nome)\s+)?(?P<resto>.+)$",
    re.IGNORECASE | re.DOTALL,
)
_DENTRO = re.compile(
    r"^(?P<nome>.+)\s+(?:dentro\s+d[aeo]s?|em)\s+(?P<destino>.+)$", re.IGNORECASE
)
_AQUI = re.compile(r"^(?P<nome>.+)\s+aqui$", re.IGNORECASE)
_PARA = re.compile(r"^(?P<antes>.+)\s+(?:para|pra)\s+(?P<novo>.+)$", re.IGNORECASE)
_PONTO = re.compile(r"\s+ponto\s+", re.IGNORECASE)


def _limpar(texto: str) -> str:
    """Junta espaços e tira a pontuação que o Whisper põe no fim."""
    return re.sub(r"\s+", " ", texto).strip().rstrip(".!?,;:").strip()


def interpretar_criar(original: str, tipo: str) -> tuple[str, str | None] | None:
    """(nome, destino falado) de "crie a pasta X dentro de Y"; destino None = pasta atual."""
    achou = _VERBO.match(original)
    if not achou:
        return None
    resto, destino = _limpar(achou.group("resto")), None
    parte = _DENTRO.match(resto)  # guloso: vale o último "dentro de" ou "em"
    if parte:
        resto, destino = parte.group("nome"), _limpar(parte.group("destino"))
    else:
        parte = _AQUI.match(resto)
        if parte:
            resto = parte.group("nome")
    nome = _limpar(resto)
    if tipo == "arquivo":
        nome = _PONTO.sub(".", nome)  # "ideias ponto txt" -> "ideias.txt"
    return (nome, destino) if nome else None


def interpretar_renomear(original: str, tipo: str) -> str | None:
    """O novo nome: o que vem depois do último "para" da frase."""
    achou = _PARA.match(_limpar(original))
    if not achou:
        return None
    novo = _limpar(achou.group("novo"))
    if tipo == "arquivo":
        novo = _PONTO.sub(".", novo)
    return novo or None