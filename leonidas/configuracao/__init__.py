from leonidas.configuracao import definicoes  # noqa: F401  (carrega as declarações)
from leonidas.configuracao import ajuste
from leonidas.configuracao.leitor import Configuracao, atual, carregar, recarregar
from leonidas.configuracao.opcao import Opcao
from leonidas.configuracao.registro import obter, por_voz, registrar, todas

__all__ = ["Configuracao", "Opcao", "atual", "carregar", "obter", "por_voz",
           "recarregar", "registrar", "todas", "ajuste"]