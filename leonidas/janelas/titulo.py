
"""Nome curto de uma janela para perguntas faladas.

Só vale para os apps listados aqui: nos demais, a pergunta não cita o título.
"""
import re
import textwrap

from leonidas.janelas.listagem import Janela

LIMITE = 40
NAVEGADORES = ("google-chrome.",)
EDITORES = ("dev.zed.zed.",)


def _sem_contador(titulo: str) -> str:
    return re.sub(r"^\(\d+\)\s*", "", titulo).strip()


def _navegador(titulo: str, app_nome: str) -> str:
    """O site: último trecho do título, sem o nome do navegador."""
    partes = [p.strip() for p in titulo.split(" - ") if p.strip()]
    if partes and partes[-1].casefold() == app_nome.casefold():
        partes = partes[:-1]
    return partes[-1] if partes else ""


def _editor(titulo: str) -> str:
    """O projeto: o que vem antes do arquivo."""
    return titulo.split(" — ")[0].strip()


def nome_curto(janela: Janela, app_nome: str) -> str | None:
    classe = janela.wm_class.lower()
    titulo = _sem_contador(janela.titulo)

    if classe.startswith(NAVEGADORES):
        nome = _navegador(titulo, app_nome)
    elif classe.startswith(EDITORES):
        nome = _editor(titulo)
    else:
        return None

    if not nome or nome.casefold() == app_nome.casefold():
        return None

    return textwrap.shorten(nome, width=LIMITE, placeholder="") or None
