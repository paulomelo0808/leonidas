"""Interpreta uma frase falada de anotação: em que nota, de qual projeto e o quê."""
import re
import unicodedata
from dataclasses import dataclass

from leonidas.memoria.projetos import Projeto

INBOX = "Inbox"

_DESTINOS = (
    ("Próximos Passos", r"proximos? passos?|proximas? etapas?"),
    ("Estado Atual", r"estado atual"),
    ("Decisões", r"decisoes|decisao"),
    ("Arquitetura", r"arquitetura"),
)
_NOMES = "|".join(f"(?P<d{i}>{padrao})" for i, (_, padrao) in enumerate(_DESTINOS))
# "anota" sem destino vai ao Inbox; "coloca" e parecidos exigem o nome da nota.
_ANOTA = r"\s*(?:anota|anote|anotar|registra|registre|registrar)\b"
_POE = r"\s*(?:coloca|coloque|colocar|poe|ponha|adiciona|adicione|adicionar|salva|salve|salvar)\b"
_EXPLICITO = (
    r"\s*(?:em|no|na|nas|nos)\s+(?:(?:a|o)\s+)?(?:nota\s+(?:de\s+|do\s+|da\s+)?)?"
    rf"(?:{_NOMES})\b"
)
_COPULA = r"e|sera|serao|esta|estao|vai ser|sao"
# "o estado atual do Leo é ...", "próximo passo do Leonidas será ...": nome da nota + verbo de ligação
_INICIO = rf"\s*(?:(?:o|a|os|as)\s+)?(?:{_NOMES})\b(?=.*?\b(?:{_COPULA})\b)"
_LIGA_SIMPLES = r"\s*(?:(?:que|de)\b|[:,.\-]+)"
_LIGA_FRASE = rf"\s*(?:(?:que|de|{_COPULA})\b|[:,.\-]+)"
_PREFIXO_PROJETO = re.compile(
    r"\s*(?:(?:de|do|da|no|na|em|para|pro|pra)\s+)?(?:(?:o|a)\s+)?(?:projeto\s+)?"
)


@dataclass(frozen=True)
class Anotacao:
    destino: str
    projeto: str | None
    texto: str


def _plano(texto: str) -> str:
    """Minúsculas e sem acentos, com o mesmo tamanho do original."""
    return "".join(unicodedata.normalize("NFD", c.lower())[0] for c in texto)


class _Frase:
    """A frase original e a versão normalizada, com um cursor em comum."""

    def __init__(self, texto: str):
        self.o = unicodedata.normalize("NFC", texto.strip())
        self.n = _plano(self.o)
        self.i = 0

    def casa(self, padrao: str):
        achou = re.compile(padrao).match(self.n, self.i)
        if achou:
            self.i = achou.end()
        return achou

    def resto(self) -> str:
        return self.o[self.i:].strip()


def _nome_destino(achou) -> str:
    return next(nome for i, (nome, _) in enumerate(_DESTINOS) if achou.group(f"d{i}"))


def _destino(f: _Frase):
    """(destino, regex de ligação) ou (None, None) se não for uma anotação."""
    anota = bool(f.casa(_ANOTA))
    poe = not anota and bool(f.casa(_POE))
    if anota or poe:
        achou = f.casa(_EXPLICITO)
        if achou:
            return _nome_destino(achou), _LIGA_SIMPLES
    f.casa(r"\s*que\b")
    if f.casa(r"\s*(?:decidi|decidimos)\b"):
        return "Decisões", _LIGA_SIMPLES
    achou = f.casa(_INICIO)
    if achou:
        return _nome_destino(achou), _LIGA_FRASE
    if anota:
        return INBOX, _LIGA_SIMPLES
    return None, None


def _regex_nome(nome: str) -> str:
    """Casa o nome mesmo falado com espaços ('reabilita 360')."""
    letras = [re.escape(c) for c in _plano(nome) if not c.isspace() and c not in "-_"]
    return "(?:" + r"[\s\-_]*".join(letras) + ")"


def _alvos(projetos: list[Projeto]) -> list[tuple[str, str]]:
    """(regex, pasta) de cada nome e apelido, do mais longo para o mais curto."""
    pares = [(n, p.nome) for p in projetos for n in p.nomes()]
    pares.sort(key=lambda par: -len(_plano(par[0])))
    return [(_regex_nome(nome), pasta) for nome, pasta in pares]


def _bordas(regex: str):
    return re.compile(rf"(?<!\w){regex}(?!\w)")


def _projeto_junto(f: _Frase, alvos) -> str | None:
    """Projeto citado logo depois do destino ('... do Leonidas')."""
    pos = _PREFIXO_PROJETO.match(f.n, f.i).end()
    for regex, pasta in alvos:
        achou = _bordas(regex).match(f.n, pos)
        if achou:
            f.i = achou.end()
            return pasta
    return None


def _projeto_em_qualquer_lugar(n: str, pos: int, alvos) -> str | None:
    achados = []
    for regex, pasta in alvos:
        achou = _bordas(regex).search(n, pos)
        if achou:
            achados.append((achou.start(), -achou.end(), pasta))
    return min(achados)[2] if achados else None


def _cortar_final(texto: str, regexes: list[str]) -> str:
    """Tira do fim o 'no Reabilita360', já que a nota é daquele projeto."""
    plano = _plano(texto)
    for regex in regexes:
        achou = re.search(
            rf"\s+(?:no|na|do|da|em|para|pro|pra)\s+(?:projeto\s+)?{regex}[\s.!?]*$", plano
        )
        if achou:
            return texto[: achou.start()].rstrip()
    return texto


def _limpar(texto: str) -> str:
    texto = texto.strip().rstrip(" .!?")
    return texto[:1].upper() + texto[1:]


def interpretar(
    frase: str, projetos: list[Projeto], ultimo: str | None = None
) -> Anotacao | None:
    """Devolve a anotação pedida, ou None se a frase não for uma anotação."""
    f = _Frase(frase)
    destino, liga = _destino(f)
    if destino is None:
        return None
    alvos = _alvos(projetos)
    projeto = None if destino == INBOX else _projeto_junto(f, alvos)
    while f.casa(liga):
        pass
    projeto = projeto or _projeto_em_qualquer_lugar(f.n, f.i, alvos)
    if destino != INBOX:
        projeto = projeto or ultimo
    texto = f.resto()
    if projeto and destino != INBOX:
        texto = _cortar_final(texto, [r for r, pasta in alvos if pasta == projeto])
    texto = _limpar(texto)
    return Anotacao(destino, projeto, texto) if texto else None


def projeto_citado(texto: str, projetos: list[Projeto]) -> str | None:
    """Projeto citado numa resposta curta, como "Reabilita360" ou "no reabilita 360"."""
    return _projeto_em_qualquer_lugar(_plano(texto), 0, _alvos(projetos))
