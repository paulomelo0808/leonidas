"""Liga a memória em disco do Leo: histórico de comandos e contexto (caderno, navegação)."""
from leonidas import despacho, historico, perguntas
from leonidas.banco import armazem
from leonidas.banco import perguntas as banco_perguntas


def ativar() -> None:
    hist = historico.Historico()
    historico.usar(hist)
    despacho.usar_historico(hist)
    memoria = armazem.Armazem()
    memoria.limpar_vencidos()
    armazem.usar(memoria)
    perguntas.guardar = banco_perguntas.guardar