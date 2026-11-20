"""Liga a memória em disco do Leo: histórico de comandos e contexto (caderno, navegação)."""
from leonidas import despacho, historico
from leonidas.banco import armazem


def ativar() -> None:
    hist = historico.Historico()
    historico.usar(hist)
    despacho.usar_historico(hist)
    memoria = armazem.Armazem()
    memoria.limpar_vencidos()
    armazem.usar(memoria)