"""Liga a memória em disco do Leo: histórico de comandos e contexto (caderno, navegação)."""
from leonidas import despacho
from leonidas.banco import armazem
from leonidas.historico import Historico


def ativar() -> None:
    despacho.usar_historico(Historico())
    memoria = armazem.Armazem()
    memoria.limpar_vencidos()
    armazem.usar(memoria)