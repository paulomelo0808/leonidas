"""Grava anotações no vault: sempre acrescentando ao fim da nota."""
from datetime import datetime
from pathlib import Path

from leonidas.memoria.anotar import INBOX, Anotacao
from leonidas.memoria.notas import chave, vault
from leonidas.memoria.projetos import PASTA

PASTA_INBOX = "00-Inbox"


def caminho_da_nota(anotacao: Anotacao, base: Path) -> Path:
    if anotacao.destino == INBOX:
        return base / PASTA_INBOX / "Inbox.md"
    return base / PASTA / anotacao.projeto / f"{anotacao.destino}.md"


def linha(anotacao: Anotacao, agora: datetime) -> str:
    if anotacao.destino == "Próximos Passos":
        return f"- [ ] {anotacao.texto}"
    if anotacao.destino == INBOX:
        etiqueta = f" #{chave(anotacao.projeto)}" if anotacao.projeto else ""
        return f"- {agora:%d/%m/%Y %H:%M}: {anotacao.texto}{etiqueta}"
    return f"- {agora:%d/%m/%Y}: {anotacao.texto}"


def _termina_em_quebra(caminho: Path) -> bool:
    with caminho.open("rb") as arq:
        arq.seek(0, 2)
        if arq.tell() == 0:
            return True
        arq.seek(-1, 2)
        return arq.read(1) == b"\n"


def gravar(
    anotacao: Anotacao, raiz: Path | None = None, agora: datetime | None = None
) -> Path:
    """Acrescenta a anotação ao fim da nota certa e devolve o caminho dela."""
    if anotacao.destino != INBOX:
        if not anotacao.projeto or Path(anotacao.projeto).name != anotacao.projeto:
            raise ValueError("Projeto inválido para a anotação.")
    caminho = caminho_da_nota(anotacao, vault(raiz))
    if anotacao.destino == INBOX:
        caminho.parent.mkdir(parents=True, exist_ok=True)
    novo = not caminho.exists()
    precisa_quebra = not novo and not _termina_em_quebra(caminho)
    with caminho.open("a", encoding="utf-8") as arq:
        if novo:
            arq.write(f"# {anotacao.destino}\n\n")
        elif precisa_quebra:
            arq.write("\n")
        arq.write(linha(anotacao, agora or datetime.now()) + "\n")
    return caminho




def desfazer(caminho: Path, linha: str) -> bool:
    """Tira a linha gravada, só se ela ainda for a última da nota."""
    try:
        texto = caminho.read_text(encoding="utf-8")
    except OSError:
        return False
    final = linha + "\n"
    if texto != final and not texto.endswith("\n" + final):
        return False
    caminho.write_text(texto[: -len(final)], encoding="utf-8")
    return True