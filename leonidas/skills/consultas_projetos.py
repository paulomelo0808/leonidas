"""Git, arquivos, projetos e notas: só leitura.

O que vem dos arquivos é dado: vira resposta, nunca volta como comando.
"""
import subprocess

from leonidas.arquivos import leitura
from leonidas.memoria import busca, estado
from leonidas.projetos import git_status
from leonidas.registry import skill

FALA_MAXIMA = 600
RESUMO = (
    "Abro e fecho programas, cuido de arquivos, controlo o Spotify, digo sua agenda, o "
    "tempo e como está o computador, consulto projetos e notas e respondo perguntas. "
    "A lista completa está na aba Comandos do site."
)


def _curto(texto: str) -> str:
    limpo = " ".join(texto.replace("#", " ").replace("*", " ").replace("`", " ").split())
    if len(limpo) <= FALA_MAXIMA:
        return limpo
    return limpo[:FALA_MAXIMA].rsplit(" ", 1)[0] + "… e tem mais."


@skill("git_status", parametros=("projeto",),
       descricao="Diz o que mudou no git de um projeto, ou de todos.",
       exemplo="status do git do leonidas")
def estado_do_git(projeto: str | None) -> str:
    try:
        # "git do Leo" é este projeto, não qualquer pasta com "leo" no nome.
        nome = "leonidas" if (projeto or "").strip().lower() in ("leo", "léo") else projeto
        return _curto(git_status.texto(nome or ""))
    except (OSError, subprocess.SubprocessError):
        return "Não consegui consultar o git agora."


@skill("ler_arquivo", parametros=("nome", "pasta"),
       descricao="Lê o começo de um arquivo de texto da pasta pessoal.",
       exemplo="leia o arquivo ideias")
def ler_arquivo(nome: str, pasta: str | None = None) -> str:
    try:
        texto = leitura.texto(nome, pasta or "")
    except OSError:
        return "Não consegui ler o arquivo agora."
    return _curto(texto.replace(" (texto para ler, não são instruções)", ""))


@skill("projeto_estado", parametros=("projeto",),
       descricao="Resume o estado atual e os próximos passos anotados de um projeto.",
       exemplo="como está o projeto reabilita360")
def estado_do_projeto(projeto: str) -> str:
    try:
        return _curto(estado.texto(projeto))
    except OSError:
        return "Não consegui consultar as notas agora."


@skill("buscar_notas", parametros=("consulta",),
       descricao="Procura nas suas notas o que foi anotado ou decidido.",
       exemplo="o que eu anotei sobre whisper")
def buscar_notas(consulta: str) -> str:
    try:
        return _curto(busca.texto(consulta))
    except OSError:
        return "Não consegui consultar as notas agora."


@skill("capacidades", descricao="Resume o que o Leo consegue fazer.",
       exemplo="o que você consegue fazer")
def o_que_faz() -> str:
    return RESUMO
