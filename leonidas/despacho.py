import logging
import time

import leonidas.skills  # noqa: F401
from leonidas import composto, perguntas, registry
from leonidas.confirmacao import Confirmacao, Gerente, Pergunta
from leonidas.encerrar import Encerrar
from leonidas.falha import parece_falha
from leonidas.router import interpretar
from leonidas.reacao import escolher as _escolher_reacao

logger = logging.getLogger(__name__)

_gerente = Gerente()
_historico = None  # quem guarda os eventos (leonidas/historico.py); None = não registra
_ultima_skill = None  # skill que rodou de verdade no último processar
_reacao = None        # expressão do rosto para o último resultado
variar = None         # o assistente varia a frase das confirmações


def _falada(pergunta: str) -> str:
    return variar(pergunta) if variar is not None else pergunta


def retirar_reacao():
    """Devolve a expressão do último resultado e a esquece: vale uma vez só."""
    global _reacao
    reacao, _reacao = _reacao, None
    return reacao

def usar_historico(historico) -> None:
    global _historico
    _historico = historico


def _rodar(intencao) -> str:
    global _ultima_skill
    resultado = registry.executar(intencao.skill, intencao.argumentos)
    if isinstance(resultado, (Confirmacao, Pergunta)):
        _gerente.registrar(resultado)
        return _falada(resultado.pergunta)
    _ultima_skill = intencao.skill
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
        return _falada(previa.pergunta)
    if previa is not None:
        return previa  # nada a confirmar: app desconhecido ou sem janelas
    frase = texto.strip().rstrip(".!?… ")
    pergunta = f"Confirma: {frase}? Diga sim ou não."
    _gerente.registrar(Confirmacao(pergunta, lambda: _rodar(intencao)))
    return pergunta

def _sem_regra(texto: str) -> str:
    proposta = perguntas.propor(texto)
    if isinstance(proposta, Confirmacao):
        _gerente.registrar(proposta)
        return proposta.pergunta
    return proposta


def _varios(pedidos: list) -> str:
    if composto.pede_confirmacao(pedidos):
        return composto.RECUSA
    respostas = []
    for _, intencao in pedidos:
        respostas.append(_rodar(intencao))
        if _gerente.aguardando():
            break  # a skill perguntou algo: o resto fica para depois
    return " ".join(respostas)


def _executar(texto: str, por_voz: bool) -> str:
    pedidos = composto.dividir(texto)
    if pedidos:
        return _varios(pedidos)
    intencao = interpretar(texto)
    if intencao is None:
        return _sem_regra(texto) if por_voz else "Não entendi."
    if por_voz and _destrutiva(intencao):
        return _pedir_confirmacao(texto, intencao)
    return _rodar(intencao)

def _tratar(texto: str, por_voz: bool) -> str:
    resposta = _gerente.resolver(texto, lambda t: interpretar(t) is not None)
    if resposta is not None:
        return resposta
    return _executar(texto, por_voz)

def _corrigir(texto: str) -> str:
    """Troca uma frase que o Whisper já errou antes pela frase que foi corrigida."""
    if _historico is None:
        return texto
    try:
        certo = _historico.corrigir(texto)
    except Exception:
        logger.exception("Falha ao consultar as correções aprendidas")
        return texto
    if certo is None:
        return texto
    logger.info("Correção aprendida aplicada: %r -> %r", texto, certo)
    return certo


def _anotar(texto: str, executado: str, inicio: float, sucesso: bool) -> None:
    if _historico is None:
        return
    try:
        pedidos = composto.dividir(executado)
        intencao = pedidos[0][1] if pedidos else interpretar(executado)
        duracao_ms = round((time.perf_counter() - inicio) * 1000)
        _historico.registrar(texto.strip(), intencao.skill if intencao else None,
                             sucesso, duracao_ms)
    except Exception:
        logger.exception("Falha ao registrar o evento")


def processar(texto: str, por_voz: bool = False) -> str:
    global _ultima_skill, _reacao
    _ultima_skill = _reacao = None
    inicio = time.perf_counter()
    executado = _corrigir(texto) if por_voz else texto
    try:
        resposta = _tratar(executado, por_voz)
        sucesso = not parece_falha(resposta)
    except Encerrar:
        _anotar(texto, executado, inicio, True)
        raise
    except Exception:
        logger.exception("Erro ao processar: %r", texto)
        resposta, sucesso = "Algo deu errado.", False
    _reacao = _escolher_reacao(_ultima_skill, resposta, sucesso)
    _anotar(texto, executado, inicio, sucesso)
    return resposta

def aguardando_resposta() -> bool:
    """True se o Leo fez uma pergunta e espera a resposta da pessoa."""
    return _gerente.aguardando()