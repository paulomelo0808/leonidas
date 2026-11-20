"""Frases de voz derivadas das configurações marcadas como mudáveis por voz."""
import re

from leonidas.configuracao.opcao import Opcao
from leonidas.configuracao.registro import por_voz
from leonidas.texto import normalizar

_VERBOS_AJUSTE = "fala|fale|falar|fica|fique|ficar|deixa|deixe|deixar|vai"
_PERGUNTA = (
    r"(?:(?:qual|quanto|quais) (?:e |eh |sao )?"
    r"|(?:me )?(?:diz|diga|fala|fale|mostra|mostre) )?"
)
_PREPOSICOES = {"da", "de", "do", "das", "dos"}
_VERBOS_DEFINIR = "poe|ponha|bota|bote|coloca|coloque|define|defina|muda|mude|ajusta|ajuste|deixa|deixe|fica|fique|usa|use"
_VERBOS_RESTAURAR = _VERBOS_DEFINIR + "|volta|volte|voltar|restaura|restaure|restaurar|reseta|redefine|redefina"


def padrao_definir(opcao: Opcao) -> str:
    return (rf"^(?:(?:{_VERBOS_DEFINIR}) )?(?:(?:a|o) )?(?P<alvo>{_padrao_nome(opcao)})"
            r" (?:em|para|pra|como|igual a|de) (?P<numero>\d+(?: \d+)?)$")


def padrao_restaurar(opcao: Opcao) -> str:
    return (rf"^(?:(?:{_VERBOS_RESTAURAR}) )?(?:(?:a|o) )?(?P<alvo>{_padrao_nome(opcao)})"
            r" (?:(?:para|pra|ao|no|a) )?(?:o )?(?:padrao|original|normal)$")

def _rotulo(opcao: Opcao, indice: int) -> str:
    return normalizar(opcao.rotulos_voz[indice])


def _padrao_nome(opcao: Opcao) -> str:
    partes = [
        r"d[aeo]s?" if palavra in _PREPOSICOES else re.escape(palavra)
        for palavra in normalizar(opcao.nome_falado).split()
    ]
    return " ".join(partes)


def padrao_ajuste() -> str | None:
    rotulos = sorted(
        {_rotulo(o, i) for o in por_voz() for i in (0, 1)}, key=len, reverse=True
    )
    if not rotulos:
        return None
    alternativas = "|".join(re.escape(r) for r in rotulos)
    return rf"^(?:(?:{_VERBOS_AJUSTE}) )?(?P<pedido>{alternativas})$"


def padrao_consulta(opcao: Opcao) -> str:
    return rf"^{_PERGUNTA}(?:(?:a|o) )?(?P<alvo>{_padrao_nome(opcao)})(?: (?:atual|agora))?$"


def regras() -> list[tuple[str, str]]:
    """Pares (regex, skill) para colocar no começo de REGRAS."""
    lista = []
    ajuste = padrao_ajuste()
    if ajuste:
        lista.append((ajuste, "configurar"))
    lista += [(padrao_consulta(o), "consultar_config") for o in por_voz()]
    lista += [(padrao_definir(o), "definir_config") for o in por_voz()]
    lista += [(padrao_restaurar(o), "restaurar_config") for o in por_voz()]
    return lista


def opcao_do_pedido(pedido: str) -> tuple[Opcao, int] | None:
    """Do texto falado ("mais devagar") para (opção, sentido). Sentido -1 diminui o número."""
    texto = normalizar(pedido)
    for opcao in por_voz():
        for indice, sentido in ((0, -1), (1, +1)):
            if _rotulo(opcao, indice) == texto:
                return opcao, sentido
    return None


def opcao_do_alvo(alvo: str) -> Opcao | None:
    texto = normalizar(alvo)
    for opcao in por_voz():
        if re.fullmatch(_padrao_nome(opcao), texto):
            return opcao
    return None