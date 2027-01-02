"""Perguntas livres: o que não é comando pode ir para o Ollama, neste computador.

O modelo não tem ferramentas: a resposta dele é só texto para falar ou mostrar.
Por voz o Leo pergunta antes, para uma ativação sem querer não prender você.
"""
import json
import logging
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from leonidas import configuracao
from leonidas.confirmacao import Confirmacao
from leonidas.texto import normalizar, sem_conectivo

log = logging.getLogger(__name__)

URL = "http://127.0.0.1:11434/api/chat"  # só local, de propósito
MODELO_PADRAO = "qwen2.5:3b"
MODELO_CODIGO_PADRAO = "qwen2.5-coder:7b"  # só para pedidos de código digitados
TIMEOUT_CODIGO_S = 240  # modelo maior: demora a carregar e a escrever
PALAVRAS_CODIGO = frozenset(
    "codigo script programa funcao algoritmo python javascript typescript java html css "
    "sql bash".split())
RESPOSTA_MAXIMA = 500
RESPOSTA_SITE_MAXIMA = 3500
TIMEOUT_SITE_S = 120  # resposta longa demora mais
INSTRUCAO = (
    "Você é o Leo, um assistente de voz. Responda em português do Brasil, em no máximo "
    "três frases curtas, sem listas nem formatação. Você não executa ações no "
    "computador. Se não souber, diga que não sabe."
)
INSTRUCAO_SITE = (
    "Você é o Leo, um assistente. Responda por escrito, em português do Brasil, de forma "
    "direta. Quando pedirem código ou um exemplo de programação, mostre um código curto e "
    "correto em um bloco entre três crases, com a linguagem, e explique em poucas frases. "
    "Você não executa ações no computador. Se não souber, diga que não sabe."
)
# Pedidos que o site aceita mesmo sem começar como pergunta.
INICIOS_SITE = ("escreva", "escreve", "mostre um", "mostra um", "me mostra", "me mostre",
                "me da um exemplo", "me de um exemplo", "exemplo de", "codigo",
                "faz um codigo", "faca um codigo", "gere um codigo")
PERGUNTA = "Não sei de cor. Quer que eu pense?"
DETALHE = "Não entendi o comando. Pode dizer com mais detalhes?"
FALHA = "Não consegui pensar agora. Confira se o Ollama está ligado."
PAREI = "Parei."
ACEITA = frozenset({"pensa", "pense", "pesquisa", "pesquise", "pergunta", "manda"})

# Começos de comando: se nenhuma regra casou, falta detalhe; não é pergunta.
VERBOS = frozenset("""abra abre abrir feche fecha fechar mova move mover copie copia
copiar apague apaga exclua exclui renomeie renomeia crie cria toca toque pausa pause
maximize minimize esvazie compacte extraia anote""".split())
INICIOS = ("o que", "quem", "qual", "quais", "como", "quando", "onde", "por que",
           "porque", "quanto", "quantos", "me explica", "me explique", "explica",
           "explique", "defina", "me diz", "existe", "para que")

# Pedidos que só fazem sentido depois de outra pergunta.
CONTINUACOES = ("me da", "me de", "de um", "da um", "e se", "e o", "e a", "e para",
                "mais um", "mais detalhes", "fala mais", "resume", "resuma", "continua",
                "continue", "nao entendi")

# O modelo pequeno tende a repetir a definição: o pedido de exemplo vai explicado.
PEDIDO_EXEMPLO = ("{pedido} Conte uma situação concreta do dia a dia, citando um aplicativo "
                  "ou objeto conhecido. Não repita a definição.")

# Só o pedido solto é reescrito; "um exemplo em Python" vai como foi dito.
SO_EXEMPLO = frozenset("me da de dá um outro mais o exemplo".split())

lembrar = None    # a persistência devolve as últimas (pergunta, resposta)
ao_pensar = None  # o assistente avisa em voz alta que vai demorar
guardar = None    # a persistência grava pergunta e resposta
esperar = None    # o assistente consulta o modelo sem parar de ouvir o "Ei Léo"


class Interrompido(Exception):
    """Chamaram o Leo de novo enquanto ele pensava."""


def _arquivo(nome: str) -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "leonidas" / f"{nome}.txt"


def ler_ajuste(nome: str) -> str:
    """Ajustes de texto (modelo, cidade): o registro de configurações só tem números."""
    try:
        return _arquivo(nome).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return ""


def gravar_ajuste(nome: str, valor: str) -> None:
    arquivo = _arquivo(nome)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(valor + "\n", encoding="utf-8")


def modelo() -> str:
    return os.environ.get("LEONIDAS_OLLAMA_MODELO") or ler_ajuste("modelo") or MODELO_PADRAO


def modelo_codigo() -> str:
    return ler_ajuste("modelo_codigo") or MODELO_CODIGO_PADRAO


def pede_codigo(texto: str) -> bool:
    """Fala de programação, ou continua uma resposta que trouxe código."""
    if PALAVRAS_CODIGO & set(normalizar(texto).split()):
        return True
    anteriores = _anteriores()
    return bool(anteriores) and "```" in anteriores[-1][1] and parece_continuacao(texto)


def parece_pergunta(texto: str) -> bool:
    frase = normalizar(texto) + " "
    return any(frase.startswith(inicio + " ") for inicio in INICIOS)


def _anteriores() -> list[tuple[str, str]]:
    if lembrar is None:
        return []
    try:
        return lembrar()
    except Exception:  # sem memória o Leo ainda responde
        log.exception("Falha ao lembrar das perguntas anteriores")
        return []


def parece_continuacao(texto: str) -> bool:
    """True se continua uma pergunta recente ("me dá um exemplo")."""
    frase = normalizar(texto) + " "
    return (any(frase.startswith(inicio + " ") for inicio in CONTINUACOES)
            and bool(_anteriores()))


def _montar(texto: str, trocas: list[tuple[str, str]], instrucao: str) -> list[dict]:
    pedido = texto
    frase = normalizar(texto)
    palavras = set(frase.split())
    if "exemplo" in palavras and palavras <= SO_EXEMPLO and trocas:
        # Só a pergunta que abriu o assunto: exemplos anteriores ruins seriam copiados.
        assunto = [t for t in trocas if "exemplo" not in normalizar(t[0]).split()]
        trocas = assunto[-1:] or trocas
        pedido = PEDIDO_EXEMPLO.format(pedido=texto.strip())
    mensagens = [{"role": "system", "content": instrucao}]
    for pergunta, anterior in trocas:
        mensagens.append({"role": "user", "content": pergunta})
        mensagens.append({"role": "assistant", "content": anterior[:1500]})
    mensagens.append({"role": "user", "content": pedido})
    return mensagens


def pede_no_site(texto: str) -> bool:
    """Digitado, o que nenhuma regra entendeu vai ao modelo se for pergunta ou pedido de texto."""
    frase = normalizar(texto) + " "
    return (parece_pergunta(texto) or parece_continuacao(texto)
            or any(frase.startswith(inicio + " ") for inicio in INICIOS_SITE))


def propor(texto: str):
    """O que fazer, por voz, com uma frase que nenhuma regra entendeu."""
    palavras = normalizar(sem_conectivo(texto)).split()
    if len(palavras) < 2:
        return "Não entendi."  # a voz erra palavras soltas
    if palavras[0] in VERBOS:
        return DETALHE
    if not configuracao.atual().valor("conversa.perguntar"):
        return responder(texto, avisar=True)
    return Confirmacao(PERGUNTA, lambda: responder(texto, avisar=True), ACEITA)


def _postar(corpo: dict, timeout: float) -> dict:
    pedido = urllib.request.Request(
        URL, data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json"})
    # Sem proxy: o pedido não pode sair deste computador.
    abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with abridor.open(pedido, timeout=timeout) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def _limpar(texto: str) -> str:
    texto = re.sub(r"<think>.*?</think>", " ", texto, flags=re.DOTALL)
    texto = " ".join(re.sub(r"[*#`_|>]", " ", texto).split())
    if len(texto) <= RESPOSTA_MAXIMA:
        return texto
    corte = texto[:RESPOSTA_MAXIMA]
    fim = max(corte.rfind(p) for p in ".!?")
    return corte[:fim + 1] if fim > 0 else corte.rsplit(" ", 1)[0] + "…"


def _limpar_site(texto: str) -> str:
    """Por escrito o texto fica como veio: quebras de linha e símbolos fazem o código."""
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL).strip()
    if len(texto) > RESPOSTA_SITE_MAXIMA:
        texto = texto[:RESPOSTA_SITE_MAXIMA].rstrip() + "…"
    return texto


def responder_no_site(texto: str, postar=_postar) -> str:
    return responder(texto, postar=postar, no_site=True)


def responder(texto: str, avisar: bool = False, postar=_postar, no_site: bool = False) -> str:
    if avisar and ao_pensar is not None:
        ao_pensar()
    mensagens = _montar(texto, _anteriores(), INSTRUCAO_SITE if no_site else INSTRUCAO)

    limite_s = configuracao.atual().valor("conversa.timeout_s")

    codigo = no_site and pede_codigo(texto)
    if no_site:
        limite_s = max(limite_s, TIMEOUT_CODIGO_S if codigo else TIMEOUT_SITE_S)
    usado = modelo_codigo() if codigo else modelo()

    def pedir(nome: str):
        return postar({
            "model": nome,
            "stream": False, "keep_alive": "10m",
            # Sem isso, modelos que "pensam" (qwen3) gastam o limite e devolvem vazio.
            "think": False,
            # num_ctx igual nos dois modos, para o Ollama não recarregar o modelo.
            "options": {"temperature": 0.3, "num_predict": 900 if no_site else 200,
                        "num_ctx": 4096},
            "messages": mensagens,
        }, limite_s)

    def consultar():
        try:
            return pedir(usado)
        except urllib.error.HTTPError:
            if usado == modelo():
                raise
            # O modelo de código pode não estar instalado: responde com o de sempre.
            log.warning("O modelo %s falhou; usando %s", usado, modelo(), exc_info=True)
            return pedir(modelo())

    try:
        dados = esperar(consultar) if avisar and esperar is not None else consultar()
        limpar = _limpar_site if no_site else _limpar
        resposta = limpar(str(dados["message"]["content"]))
    except Interrompido:
        return PAREI
    except (OSError, ValueError, KeyError, TypeError):
        log.warning("Falha ao consultar o Ollama", exc_info=True)
        return FALHA
    if not resposta:
        log.warning("O Ollama devolveu uma resposta vazia (modelo %s)", usado)
        return FALHA
    if guardar is not None:
        try:
            guardar(texto, resposta)
        except Exception:
            log.exception("Falha ao guardar a pergunta")
    return resposta
