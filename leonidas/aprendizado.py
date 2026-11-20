"""Deduz correções do Whisper: um comando que falhou, repetido logo depois e com sucesso."""
import difflib
from dataclasses import dataclass

from leonidas.texto import normalizar

JANELA_S = 60.0
SIMILARIDADE_MINIMA = 0.7
MINIMO_PALAVRAS = 2
MAXIMO_PALAVRAS = 8
TEXTO_LIVRE = {"anotar": "uma anotação", "eco": "uma repetição"}  # o que é ditado nunca é guardado
SKILLS_DE_TEXTO_LIVRE = frozenset(TEXTO_LIVRE)


@dataclass(frozen=True)
class Evento:
    ouvido: str
    skill: str | None
    sucesso: bool
    momento: float



def deduzir(anterior: Evento | None, atual: Evento) -> tuple[str, str] | None:
    """(frase errada, frase certa), já normalizadas, ou None se não parece uma correção.

    O pedido anterior "não funcionou" se falhou ou se nenhuma regra o reconheceu
    (skill vazia: ele foi parar no Hermes).
    """
    if anterior is None or not atual.sucesso:
        return None
    if anterior.sucesso and anterior.skill is not None:
        return None  # funcionou de verdade: era outro pedido, não um erro do Whisper
    if atual.skill is None:
        return None

    if {anterior.skill, atual.skill} & SKILLS_DE_TEXTO_LIVRE:
        return None
    if not 0 <= atual.momento - anterior.momento <= JANELA_S:
        return None
    errado, certo = normalizar(anterior.ouvido), normalizar(atual.ouvido)
    if errado == certo:
        return None
    tamanhos = (len(errado.split()), len(certo.split()))
    if min(tamanhos) < MINIMO_PALAVRAS or max(tamanhos) > MAXIMO_PALAVRAS:
        return None
    if difflib.SequenceMatcher(None, errado, certo).ratio() < SIMILARIDADE_MINIMA:
        return None
    return errado, certo