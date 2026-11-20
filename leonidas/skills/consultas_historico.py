"""Perguntas por voz sobre o histórico de comandos."""
import time

from leonidas import historico
from leonidas.aprendizado import SKILLS_DE_TEXTO_LIVRE
from leonidas.registry import skill

DESLIGADO = "O histórico está desligado."
LIVRES = {"anotar": "uma anotação", "eco": "uma repetição"}  # nunca lê em voz alta o que foi ditado


def _historico():
    hist = historico.instalado()
    return hist if hist is not None and hist.ligado() else None


def _plural(n: int, singular: str, plural: str) -> str:
    return singular if n == 1 else plural


def _texto(evento) -> str:
    if evento["skill"] in SKILLS_DE_TEXTO_LIVRE:
        return LIVRES.get(evento["skill"], "um comando")
    return evento["ouvido"].strip().rstrip(".!?… ")


def _ha(segundos: float) -> str:
    minutos = int(segundos // 60)
    if minutos < 1:
        return "agora há pouco"
    if minutos < 60:
        return f"há {minutos} {_plural(minutos, 'minuto', 'minutos')}"
    horas = minutos // 60
    if horas < 24:
        return f"há {horas} {_plural(horas, 'hora', 'horas')}"
    dias = horas // 24
    return f"há {dias} {_plural(dias, 'dia', 'dias')}"


def inicio_do_dia(agora: float) -> float:
    t = time.localtime(agora)
    return time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 0, 0, 0, 0, 0, -1))


def resposta_erros(hist, agora: float) -> str:
    erros = hist.ultimos_erros(3)
    if not erros:
        return "Nenhum erro registrado."
    itens = [f"{_texto(e)}, {_ha(agora - e['momento'])}" for e in erros]
    abertura = "O último erro foi" if len(itens) == 1 else "Os últimos erros foram"
    return f"{abertura}: " + "; ".join(itens) + "."


def resposta_hoje(hist, agora: float) -> str:
    inicio = inicio_do_dia(agora)
    total, falhas = hist.resumo_do_dia(inicio)
    if total == 0:
        return "Hoje você ainda não pediu nada."
    frase = f"Hoje você fez {total} {_plural(total, 'pedido', 'pedidos')}"
    if falhas:
        frase += ", um não funcionou" if falhas == 1 else f", {falhas} não funcionaram"
    ultimos = [_texto(e) for e in hist.pedidos_do_dia(inicio, 3)]
    abertura = "O último foi" if len(ultimos) == 1 else "Os últimos foram"
    return f"{frase}. {abertura}: " + "; ".join(ultimos) + "."


@skill(
    "ultimos_erros",
    descricao="Diz os últimos comandos que falharam.",
    exemplo="quais foram os últimos erros",
)
def ultimos_erros() -> str:
    hist = _historico()
    return DESLIGADO if hist is None else resposta_erros(hist, time.time())


@skill(
    "pedidos_de_hoje",
    descricao="Resume o que você pediu ao Leo hoje.",
    exemplo="o que pedi hoje",
)
def pedidos_de_hoje() -> str:
    hist = _historico()
    return DESLIGADO if hist is None else resposta_hoje(hist, time.time())