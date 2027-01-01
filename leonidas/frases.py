"""Varia o jeito de o Leo pedir confirmação, sem mudar o que ele entendeu."""
import random
import re

_CONFIRMACAO = re.compile(r"^(Mover|Copiar|Mandar|Fechar) (.+)\? Diga sim ou não\.$")

# {acao} começa em minúscula; {Acao}, em maiúscula. Todas pedem sim ou não.
MODELOS = (
    "{Acao}? Diga sim ou não.",
    "Posso {acao}? Sim ou não?",
    "É para {acao}? Diga sim ou não.",
    "Entendi: {acao}. Sim ou não?",
)


class Variador:
    def __init__(self, escolher=random.choice):
        self._escolher = escolher
        self._ultimo = None

    def variar(self, pergunta: str) -> str:
        casou = _CONFIRMACAO.match(pergunta)
        if not casou:
            return pergunta
        verbo, resto = casou.groups()
        modelo = self._escolher([m for m in MODELOS if m != self._ultimo])
        self._ultimo = modelo
        return modelo.format(Acao=f"{verbo} {resto}", acao=f"{verbo.lower()} {resto}")
