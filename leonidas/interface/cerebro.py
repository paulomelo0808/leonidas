"""O vault na aba Cérebro: ler, editar e criar notas. Nunca apaga nem renomeia."""
import hashlib
import os
import re
import tempfile
from pathlib import Path

from leonidas.arquivos import abrir as abridor
from leonidas.arquivos.acoes import ErroAcao
from leonidas.memoria import notas

TERMO_MAXIMO = 100
_CODIGO = re.compile(r"^```.*?(?:^```|\Z)|`[^`\n]*`", re.DOTALL | re.MULTILINE)
_LIGACAO = re.compile(r"\[\[([^\[\]\n]+)\]\]")


def _indice(raiz=None) -> dict:
    """Caminho relativo -> arquivo. Só o que está aqui pode ser aberto."""
    base = notas.vault(raiz)
    dentro = base.resolve()
    return {
        c.relative_to(base).as_posix(): c
        for c in notas.listar_notas(base)
        if c.resolve().is_relative_to(dentro)  # atalho para fora do vault não entra
    }


def listar(termo: str = "", raiz=None) -> list[str]:
    """Notas cujo caminho ou texto contém o termo, sem ligar para acentos."""
    procurado = notas.sem_acentos(termo.strip()[:TERMO_MAXIMO])
    return sorted(
        nome for nome, caminho in _indice(raiz).items()
        if not procurado
        or procurado in notas.sem_acentos(nome)
        or procurado in notas.sem_acentos(notas.corpo(caminho))
    )


def abrir(nome: str, raiz=None) -> str | None:
    caminho = _indice(raiz).get(nome)
    return None if caminho is None else notas.corpo(caminho)


def _alvos(texto: str) -> list[str]:
    """O que está entre [[ ]] fora de código, sem o rótulo (|) e sem a seção (#)."""
    achados = _LIGACAO.findall(_CODIGO.sub("", texto))
    limpos = (a.split("|")[0].split("#")[0].strip().rstrip("\\") for a in achados)
    return list(dict.fromkeys(a for a in limpos if a))


def _resolver(alvo: str, origem: str, nomes) -> str | None:
    """A nota de um link. Com nomes repetidos, vale a da mesma pasta, depois a mais rasa."""
    procurado = "/" + notas.sem_acentos(alvo.removesuffix(".md"))
    achados = [n for n in nomes if f"/{notas.sem_acentos(n[:-3])}".endswith(procurado)]
    pasta = origem.rpartition("/")[0]
    return min(
        achados,
        key=lambda n: (f"/{notas.sem_acentos(n[:-3])}" != procurado
                       if "/" in alvo else False,
                       n.rpartition("/")[0] != pasta, n.count("/"), n),
        default=None,
    )


def ligacoes(nome: str, raiz=None) -> tuple[dict, list[str]]:
    """(link escrito na nota -> nota ou None, notas que apontam para ela)."""
    indice = _indice(raiz)
    if nome not in indice:
        return {}, []
    saidas = {a: _resolver(a, nome, indice) for a in _alvos(notas.corpo(indice[nome]))}
    citada_por = sorted(
        outra for outra, caminho in indice.items()
        if outra != nome
        and any(_resolver(a, outra, indice) == nome for a in _alvos(notas.corpo(caminho)))
    )
    return saidas, citada_por


def grafo(raiz=None) -> tuple[list[str], list[list[int]]]:
    """(notas, pares de posições ligadas), sem direção, sem repetição e sem laço."""
    indice = _indice(raiz)
    nomes = sorted(indice)
    posicao = {nome: i for i, nome in enumerate(nomes)}
    pares = set()
    for nome in nomes:
        for alvo in _alvos(notas.corpo(indice[nome])):
            destino = _resolver(alvo, nome, indice)
            if destino and destino != nome:
                pares.add(tuple(sorted((posicao[nome], posicao[destino]))))
    return nomes, [list(p) for p in sorted(pares)]


class Recusa(Exception):
    """A mensagem é mostrada no site."""


def _separar(bruto: bytes) -> tuple[str, str, bool]:
    """(frontmatter, texto, usa CRLF). O frontmatter não vai para o site."""
    inteiro = bruto.decode("utf-8")
    crlf = "\r\n" in inteiro
    inteiro = inteiro.replace("\r\n", "\n")
    achou = notas._FRONTMATTER.match(inteiro)
    corte = achou.end() if achou else 0
    return inteiro[:corte], inteiro[corte:], crlf


def _versao(bruto: bytes) -> str:
    return hashlib.sha256(bruto).hexdigest()


def fonte(nome: str, raiz=None) -> tuple[str | None, str | None]:
    """(Markdown para editar, versão). Sem os dois, a nota não pode ser editada aqui."""
    caminho = _indice(raiz).get(nome)
    if caminho is None:
        return None, None
    bruto = caminho.read_bytes()
    try:
        return _separar(bruto)[1], _versao(bruto)
    except UnicodeDecodeError:
        return None, None


def salvar(nome: str, texto: str, versao: str, raiz=None) -> None:
    caminho = _indice(raiz).get(nome)
    if caminho is None:
        raise Recusa("Essa nota não existe mais. Copie seu texto antes de sair.")
    bruto = caminho.read_bytes()
    if _versao(bruto) != versao:
        raise Recusa("A nota mudou por outro lado e não foi sobrescrita. "
                     "Copie o que quiser manter, cancele e edite de novo.")
    front, _, crlf = _separar(bruto)
    inteiro = front + texto.replace("\r\n", "\n")
    novo = (inteiro.replace("\n", "\r\n") if crlf else inteiro).encode("utf-8")
    if len(novo) > notas.LIMITE_BYTES:
        raise Recusa("A nota ficou grande demais para o site.")
    alvo = caminho.resolve()
    # Grava ao lado e troca de uma vez: uma queda no meio não deixa a nota pela metade.
    numero, provisorio = tempfile.mkstemp(dir=alvo.parent, prefix=".", suffix=".tmp")
    try:
        with os.fdopen(numero, "wb") as arquivo:
            arquivo.write(novo)
        os.chmod(provisorio, alvo.stat().st_mode)
        os.replace(provisorio, alvo)
    finally:
        Path(provisorio).unlink(missing_ok=True)


def criar(nome: str, raiz=None) -> str:
    """Cria a nota numa pasta que já existe e devolve o caminho relativo."""
    partes = nome.strip().removesuffix(".md").split("/")
    if any(not p.strip() or p.startswith(".") or set(p) & set('\\:*?"<>|[]#^\0')
           for p in partes):
        raise Recusa("Nome de nota inválido.")
    base = notas.vault(raiz)
    relativo = "/".join(p.strip() for p in partes) + ".md"
    caminho = base / relativo
    if not caminho.parent.is_dir() or not caminho.parent.resolve().is_relative_to(base.resolve()):
        raise Recusa("Essa pasta não existe no cérebro.")
    try:
        with caminho.open("x", encoding="utf-8") as arquivo:
            arquivo.write(f"# {caminho.stem}\n\n")
    except FileExistsError:
        raise Recusa("Já existe uma nota com esse nome.") from None
    return relativo


def abrir_no_editor(nome: str, raiz=None, abrir=abridor.abrir) -> None:
    caminho = _indice(raiz).get(nome)
    if caminho is None:
        raise Recusa("Essa nota não existe mais.")
    try:
        abrir(caminho, Path.home())
    except ErroAcao as erro:
        raise Recusa(str(erro)) from None
