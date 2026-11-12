from pathlib import Path

CONFIRMACAO = '''import time
from dataclasses import dataclass
from typing import Callable

from leonidas.texto import normalizar

VALIDADE = 15.0  # segundos que a pergunta continua valendo
REPETICOES = 1  # quantas vezes repetir a pergunta se a resposta não for entendida
REPETIR = "Não entendi. Diga sim ou não."

SIM = {"sim", "confirma", "confirmo", "pode", "claro", "positivo"}
NAO = {"nao", "cancela", "cancelar", "deixa", "para", "negativo"}
# Em pergunta aberta, "para o Biovox" é resposta, não cancelamento.
CANCELA = NAO - {"para"}


@dataclass(frozen=True)
class Confirmacao:
    pergunta: str
    acao: Callable[[], str]


@dataclass(frozen=True)
class Pergunta:
    """Pergunta aberta (ex.: "De qual projeto?"): a próxima fala é a resposta.

    resposta recebe a fala e devolve o texto final, ou None se não entendeu.
    """

    pergunta: str
    resposta: Callable[[str], str | None]


def _primeira(texto: str) -> str:
    palavras = normalizar(texto).split()
    return palavras[0] if palavras else ""


def _classificar(texto: str) -> str | None:
    primeira = _primeira(texto)
    if primeira in NAO:
        return "nao"
    if primeira in SIM:
        return "sim"
    return None


class Gerente:
    def __init__(self, validade: float = VALIDADE, relogio=time.monotonic):
        self._validade = validade
        self._relogio = relogio
        self._pendente: Confirmacao | Pergunta | None = None
        self._desde = 0.0
        self._repetidas = 0

    def registrar(self, pendente: Confirmacao | Pergunta) -> None:
        self._pendente = pendente
        self._desde = self._relogio()
        self._repetidas = 0

    def _pendencia_valida(self) -> Confirmacao | Pergunta | None:
        pendente = self._pendente
        if pendente and self._relogio() - self._desde > self._validade:
            self._pendente = None
            return None
        return pendente

    def _repetir(self, texto: str) -> str:
        if self._repetidas < REPETICOES:
            self._repetidas += 1
            self._desde = self._relogio()
            return texto
        self._pendente = None
        return "Cancelado."

    def _resolver_pergunta(
        self, pendente: Pergunta, texto: str, e_comando: Callable[[str], bool]
    ) -> str | None:
        if _primeira(texto) in CANCELA:
            self._pendente = None
            return "Cancelado."
        if e_comando(texto):
            self._pendente = None
            return None
        final = pendente.resposta(texto)
        if final is not None:
            self._pendente = None
            return final
        return self._repetir(f"Não entendi. {pendente.pergunta}")

    def resolver(
        self, texto: str, e_comando: Callable[[str], bool] = lambda _texto: True
    ) -> str | None:
        """Resposta se o texto tratou a pendência; None se o texto é um comando novo.

        Se a resposta não é a esperada e também não é um comando conhecido (provável
        erro do reconhecimento de voz), a pergunta é repetida antes de desistir.
        """
        pendente = self._pendencia_valida()
        if pendente is None:
            return None
        if isinstance(pendente, Pergunta):
            return self._resolver_pergunta(pendente, texto, e_comando)
        resposta = _classificar(texto)
        if resposta == "sim":
            self._pendente = None
            return pendente.acao()
        if resposta == "nao":
            self._pendente = None
            return "Cancelado."
        if e_comando(texto):
            self._pendente = None
            return None
        return self._repetir(REPETIR)
'''

PROJETO_CITADO = '''def projeto_citado(texto: str, projetos: list[Projeto]) -> str | None:
    """Projeto citado numa resposta curta, como "Reabilita360" ou "no reabilita 360"."""
    return _projeto_em_qualquer_lugar(_plano(texto), 0, _alvos(projetos))
'''

TROCAS_ANOTACOES = [
    (
        "from datetime import datetime\n\nfrom leonidas.memoria import anotar, gravar, projetos\n",
        "from datetime import datetime\n\nfrom leonidas.confirmacao import Pergunta\n"
        "from leonidas.memoria import anotar, gravar, projetos\n",
    ),
    (
        'def anotar_frase(original: str) -> str:\n'
        '    lista = projetos.listar()\n'
        '    a = anotar.interpretar(original, lista, _caderno.projeto_atual())\n'
        '    if a is None:\n'
        '        return "Não entendi a anotação. Diga, por exemplo: decidi usar JWT no Reabilita360."\n'
        '    if a.destino != INBOX and a.projeto is None:\n'
        '        nomes = ", ".join(p.nome for p in lista)\n'
        '        return f"De qual projeto? Tenho {nomes}. Repita citando o projeto."\n',
        'def anotar_frase(original: str) -> str | Pergunta:\n'
        '    return _anotar(original, _caderno.projeto_atual())\n'
        '\n\n'
        'def _responder(original: str):\n'
        '    """Trata a resposta a "De qual projeto?": refaz a anotação com o projeto dito."""\n'
        '\n'
        '    def resposta(texto: str) -> str | None:\n'
        '        pasta = anotar.projeto_citado(texto, projetos.listar())\n'
        '        if pasta is None:\n'
        '            return None\n'
        '        return _anotar(original, pasta)\n'
        '\n'
        '    return resposta\n'
        '\n\n'
        'def _anotar(original: str, ultimo: str | None) -> str | Pergunta:\n'
        '    lista = projetos.listar()\n'
        '    a = anotar.interpretar(original, lista, ultimo)\n'
        '    if a is None:\n'
        '        return "Não entendi a anotação. Diga, por exemplo: decidi usar JWT no Reabilita360."\n'
        '    if a.destino != INBOX and a.projeto is None:\n'
        '        nomes = ", ".join(p.nome for p in lista)\n'
        '        return Pergunta(f"De qual projeto? Tenho {nomes}.", _responder(original))\n',
    ),
]

TROCAS_DESPACHO = [
    (
        "from leonidas.confirmacao import Confirmacao, Gerente",
        "from leonidas.confirmacao import Confirmacao, Gerente, Pergunta",
    ),
    (
        "if isinstance(resultado, Confirmacao):",
        "if isinstance(resultado, (Confirmacao, Pergunta)):",
    ),
]

TROCAS_TESTE = [
    (
        'resposta.startswith("De qual projeto?")',
        'resposta.pergunta.startswith("De qual projeto?")',
    ),
]


def trocar(caminho: str, trocas) -> str:
    texto = Path(caminho).read_text(encoding="utf-8")
    for velho, novo in trocas:
        assert texto.count(velho) == 1, f"{caminho}: {velho[:45]!r} aparece {texto.count(velho)}x"
        texto = texto.replace(velho, novo)
    return texto


anotar_py = Path("leonidas/memoria/anotar.py").read_text(encoding="utf-8")
assert "def projeto_citado" not in anotar_py, "projeto_citado já existe"

novos = {
    "leonidas/confirmacao.py": CONFIRMACAO,
    "leonidas/memoria/anotar.py": anotar_py.rstrip("\n") + "\n\n\n" + PROJETO_CITADO,
    "leonidas/skills/anotacoes.py": trocar("leonidas/skills/anotacoes.py", TROCAS_ANOTACOES),
    "leonidas/despacho.py": trocar("leonidas/despacho.py", TROCAS_DESPACHO),
    "testes/test_skill_anotacoes.py": trocar("testes/test_skill_anotacoes.py", TROCAS_TESTE),
}

for caminho, texto in novos.items():
    Path(caminho).write_text(texto, encoding="utf-8")
    print("ok", caminho)