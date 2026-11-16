"""Correção determinística da transcrição: erros do Whisper que já vimos."""
import re

# O que o Whisper escreveu -> o que foi dito (sempre palavra ou frase inteira).
CORRECOES = {
    "geek": "git",
    "geitch": "git",
    "gechi": "git",
    "geach": "git",
    "de each": "git",
    "requerimento": "requirements",
    "recalimentes": "requirements",
    "duleonidas": "do Leonidas",
    "loan-eaders": "Leonidas",
    "baja": "barra",
    "ambrapasta": "abra pasta",
    "ambra": "abra",
    "apasta": "a pasta",
    "avonsach": "avançar",
    "avonçar": "avançar",
    "avonça": "avançar",
    "homey": "home",
    "avança": "avançar",
}

_RE = re.compile(
    r"(?<!\w)("
    + "|".join(map(re.escape, sorted(CORRECOES, key=len, reverse=True)))
    + r")(?!\w)",
    re.I,
)


def _trocar(m: re.Match) -> str:
    certo = CORRECOES[m.group(1).lower()]
    if m.group(1)[0].isupper():
        certo = certo[0].upper() + certo[1:]
    return certo


def corrigir_transcricao(texto: str) -> str:
    """Troca as variantes erradas conhecidas pela palavra que foi dita."""
    return _RE.sub(_trocar, texto)
