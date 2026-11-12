import logging

import leonidas.skills  # noqa: F401
from leonidas import cerebro, registry
from leonidas.confirmacao import Confirmacao, Gerente, Pergunta
from leonidas.encerrar import Encerrar
from leonidas.router import interpretar
from leonidas.texto import normalizar

logger = logging.getLogger(__name__)

_gerente = Gerente()


def _rodar(intencao) -> str:
    resultado = registry.executar(intencao.skill, intencao.argumentos)
    if isinstance(resultado, (Confirmacao, Pergunta)):
        _gerente.registrar(resultado)
        return resultado.pergunta
    return resultado

def _destrutiva(intencao) -> bool:
    alvo = registry.obter(intencao.skill)
    return alvo is not None and alvo.destrutiva

def _previa(intencao):
    """O que a própria skill propõe antes de rodar: uma pergunta ou uma resposta final."""
    alvo = registry.obter(intencao.skill)
    previa = getattr(alvo, "previa", None)
    return previa(**intencao.argumentos) if previa else None

def _pedir_confirmacao(texto: str, intencao) -> str:
    # Por voz, o Whisper pode errar ou alucinar um comando: nada destrutivo roda sem "sim".
    # Se a skill oferece uma prévia, a pergunta dela vale no lugar da genérica.
    previa = _previa(intencao)
    if isinstance(previa, Confirmacao):
        _gerente.registrar(previa)
        return previa.pergunta
    if previa is not None:
        return previa  # nada a confirmar: app desconhecido ou sem janelas
    frase = texto.strip().rstrip(".!?… ")
    pergunta = f"Confirma: {frase}? Diga sim ou não."
    _gerente.registrar(Confirmacao(pergunta, lambda: _rodar(intencao)))
    return pergunta

def _uma_palavra(texto: str) -> bool:
    return len(normalizar(texto).split()) < 2

def _executar(texto: str, por_voz: bool) -> str:
    intencao = interpretar(texto)
    if intencao is None:
        if por_voz and _uma_palavra(texto):
            return "Não entendi."  # a voz erra palavras soltas; não vale chamar o Hermes
        return cerebro.perguntar(texto) or "Não entendi."
    if por_voz and _destrutiva(intencao):
        return _pedir_confirmacao(texto, intencao)
    return _rodar(intencao)

def _tratar(texto: str, por_voz: bool) -> str:
    resposta = _gerente.resolver(texto, lambda t: interpretar(t) is not None)
    if resposta is not None:
        return resposta
    return _executar(texto, por_voz)

def processar(texto: str, por_voz: bool = False) -> str:
    try:
        return _tratar(texto, por_voz)
    except Encerrar:
        raise
    except Exception:
        logger.exception("Erro ao processar: %r", texto)
        return "Algo deu errado."
