"""Skills do cérebro: anotar no vault e desfazer a última anotação."""
from datetime import datetime

from leonidas.memoria import anotar, gravar, projetos
from leonidas.memoria.anotar import INBOX, Anotacao
from leonidas.memoria.caderno import Caderno, Gravacao
from leonidas.registry import skill

# Lembra o último projeto citado e a última linha gravada (vale só nesta execução).
_caderno = Caderno()


def _resposta(a: Anotacao) -> str:
    if a.destino == INBOX:
        return f"Anotei no Inbox: {a.texto}."
    return f"Anotei em {a.destino} do {a.projeto}: {a.texto}."


@skill("anotar", parametros=("original",))
def anotar_frase(original: str) -> str:
    lista = projetos.listar()
    a = anotar.interpretar(original, lista, _caderno.projeto_atual())
    if a is None:
        return "Não entendi a anotação. Diga, por exemplo: decidi usar JWT no Reabilita360."
    if a.destino != INBOX and a.projeto is None:
        nomes = ", ".join(p.nome for p in lista)
        return f"De qual projeto? Tenho {nomes}. Repita citando o projeto."
    agora = datetime.now()
    try:
        caminho = gravar.gravar(a, agora=agora)
    except (OSError, ValueError):
        return "Não consegui anotar agora."
    _caderno.registrar(a.projeto, Gravacao(caminho, gravar.linha(a, agora)))
    return _resposta(a)


@skill("desfazer_anotacao")
def desfazer_anotacao() -> str:
    ultima = _caderno.ultima()
    if ultima is None:
        return "Não tenho anotação para desfazer."
    feito = gravar.desfazer(ultima.caminho, ultima.linha)
    _caderno.esquecer_ultima()
    return "Desfeito." if feito else "Não consegui desfazer: a nota mudou depois dessa anotação."