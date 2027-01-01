"""Liga a memória em disco do Leo: histórico de comandos e contexto (caderno, navegação)."""
from leonidas import configuracao, despacho, historico, perguntas
from leonidas.banco import armazem
from leonidas.banco import perguntas as banco_perguntas


MEMORIA_S = 10 * 60   # depois disso é outro assunto
MEMORIA_TROCAS = 3    # pouco, para o modelo pequeno não se perder


def _dias() -> int:
    return configuracao.atual().valor("seguranca.retencao_dias")


def _guardar(pergunta: str, resposta: str) -> None:
    if _dias() > 0:
        banco_perguntas.guardar(pergunta, resposta)


def _lembrar() -> list[tuple[str, str]]:
    if _dias() <= 0:
        return []
    return banco_perguntas.recentes(MEMORIA_S, MEMORIA_TROCAS)


def ativar() -> None:
    hist = historico.Historico()
    historico.usar(hist)
    despacho.usar_historico(hist)
    memoria = armazem.Armazem()
    memoria.limpar_vencidos()
    armazem.usar(memoria)
    perguntas.guardar = _guardar
    perguntas.lembrar = _lembrar